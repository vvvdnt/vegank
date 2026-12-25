from io import BytesIO
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from blueprint import generate_pwd_blueprint_pdf
from corridors import PRESET_CORRIDORS
from fetcher import fetch_and_cache_corridor, fetch_corridor_live
from physics import analyze_corridor

app = FastAPI(title="VEGANK Corridor Auditor API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory cache of computed audits (supports both presets and live custom scans)
AUDIT_CACHE: dict[str, dict] = {}


class CustomScanRequest(BaseModel):
    start_lat: float = Field(..., ge=6.0, le=38.0)
    start_lon: float = Field(..., ge=68.0, le=98.0)
    end_lat: float = Field(..., ge=6.0, le=38.0)
    end_lon: float = Field(..., ge=68.0, le=98.0)
    highway: str = "Custom NH/SH"
    design_speed_kmh: int = Field(90, ge=40, le=120)
    lanes: int = Field(4, ge=2, le=8)


def get_or_compute_audit(corridor_id: str, refresh: bool = False) -> dict:
    if not refresh and corridor_id in AUDIT_CACHE:
        return AUDIT_CACHE[corridor_id]

    if corridor_id not in PRESET_CORRIDORS:
        raise HTTPException(status_code=404, detail=f"Corridor '{corridor_id}' not found.")

    raw = fetch_and_cache_corridor(corridor_id, force_refresh=refresh)
    audit = analyze_corridor(raw)
    AUDIT_CACHE[corridor_id] = audit
    return audit


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "VEGANK", "presets_loaded": len(PRESET_CORRIDORS)}


@app.get("/api/corridors")
def list_corridors():
    return list(PRESET_CORRIDORS.values())


@app.get("/api/audit/{corridor_id}")
def audit_preset_corridor(corridor_id: str, refresh: bool = Query(False)):
    try:
        return get_or_compute_audit(corridor_id, refresh=refresh)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/audit/custom")
def audit_custom_corridor(req: CustomScanRequest):
    try:
        meta = {
            "id": "custom_live",
            "highway": req.highway,
            "name": f"{req.highway} Custom Scan ({req.start_lat:.3f},{req.start_lon:.3f} -> {req.end_lat:.3f},{req.end_lon:.3f})",
            "region": "India (Live OSM + Copernicus DEM Scan)",
            "hazard_profile": "On-demand geometry, slope, and rural ribbon audit",
            "start": [req.start_lat, req.start_lon],
            "end": [req.end_lat, req.end_lon],
            "design_speed_kmh": req.design_speed_kmh,
            "lanes": req.lanes,
        }
        raw = fetch_corridor_live(meta["start"], meta["end"], meta=meta)
        audit = analyze_corridor(raw)
        AUDIT_CACHE["custom_live"] = audit
        return audit
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/blueprint/{corridor_id}/{trap_id}")
def download_pwd_blueprint(corridor_id: str, trap_id: str, inline: bool = Query(False)):
    audit = get_or_compute_audit(corridor_id, refresh=False)
    trap = next((t for t in audit["traps"] if t["trap_id"] == trap_id), None)
    if not trap:
        raise HTTPException(status_code=404, detail=f"Trap '{trap_id}' not found in '{corridor_id}'.")

    pdf_bytes = generate_pwd_blueprint_pdf(audit, trap)
    disposition = "inline" if inline else "attachment"
    filename = f"VEGANK_{trap_id}_PWD_Spec.pdf"

    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'{disposition}; filename="{filename}"'},
    )