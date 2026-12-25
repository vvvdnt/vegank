import json
import math
import time
from pathlib import Path
import requests

from corridors import PRESET_CORRIDORS

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

OSRM_URL = "https://router.project-osrm.org/route/v1/driving"
OPEN_METEO_ELEVATION_URL = "https://api.open-meteo.com/v1/elevation"
OVERPASS_ENDPOINTS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
HEADERS = {"User-Agent": "VEGANK-Highway-Auditor/1.0 (Road Safety Hackathon)"}


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def fetch_osm_route_geometry(start: list[float], end: list[float]) -> list[dict]:
    """Fetch exact ordered OpenStreetMap highway centerline via OSRM."""
    slat, slon = start
    elat, elon = end
    url = f"{OSRM_URL}/{slon},{slat};{elon},{elat}"
    params = {"overview": "full", "geometries": "geojson"}
    print(f"  -> Pulling OSM highway centerline via OSRM ({slat},{slon} -> {elat},{elon})...")
    resp = requests.get(url, params=params, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    routes = data.get("routes") or []
    if not routes:
        raise RuntimeError("OSRM returned no driving route for these coordinates.")

    coords = routes[0]["geometry"]["coordinates"]
    points = []
    cum_m = 0.0
    for idx, (lon, lat) in enumerate(coords):
        if idx > 0:
            prev = points[-1]
            cum_m += haversine_m(prev["lat"], prev["lon"], lat, lon)
        points.append({"lat": round(lat, 6), "lon": round(lon, 6), "dist_m": round(cum_m, 2)})

    return points


def attach_elevation(points: list[dict], sample_step_m: float = 180.0) -> list[dict]:
    """Sample points every ~180 m, query Open-Meteo Copernicus DEM with 429 retry, and interpolate."""
    if not points:
        return points

    sample_indices = [0]
    last_dist = 0.0
    for i in range(1, len(points) - 1):
        if points[i]["dist_m"] - last_dist >= sample_step_m:
            sample_indices.append(i)
            last_dist = points[i]["dist_m"]
    if sample_indices[-1] != len(points) - 1:
        sample_indices.append(len(points) - 1)

    sample_elevs: list[float] = []
    batch_size = 95
    print(f"  -> Fetching Copernicus DEM elevation for {len(sample_indices)} stations...")

    for start_i in range(0, len(sample_indices), batch_size):
        chunk = sample_indices[start_i : start_i + batch_size]
        lats = ",".join(f"{points[i]['lat']:.5f}" for i in chunk)
        lons = ",".join(f"{points[i]['lon']:.5f}" for i in chunk)

        elevs = None
        for attempt in range(1, 5):
            resp = requests.get(
                OPEN_METEO_ELEVATION_URL,
                params={"latitude": lats, "longitude": lons},
                headers=HEADERS,
                timeout=30,
            )
            if resp.status_code == 429:
                wait_s = 3 * attempt
                print(f"     Rate-limited by Open-Meteo (429), retrying in {wait_s}s...")
                time.sleep(wait_s)
                continue
            resp.raise_for_status()
            elevs = resp.json().get("elevation", [])
            break

        if elevs is None or len(elevs) != len(chunk):
            raise RuntimeError("Open-Meteo elevation request failed after retries.")

        sample_elevs.extend(float(e) for e in elevs)
        time.sleep(1.2)

    sample_dists = [points[i]["dist_m"] for i in sample_indices]
    seg = 0
    for pt in points:
        d = pt["dist_m"]
        while seg < len(sample_dists) - 2 and sample_dists[seg + 1] < d:
            seg += 1
        d0, d1 = sample_dists[seg], sample_dists[seg + 1]
        e0, e1 = sample_elevs[seg], sample_elevs[seg + 1]
        t = 0.0 if d1 == d0 else (d - d0) / (d1 - d0)
        pt["elev_m"] = round(e0 + t * (e1 - e0), 2)

    return points


def fetch_nearby_settlements(points: list[dict], max_dist_m: float = 550.0) -> list[dict]:
    """Pull villages, residential zones, schools, and hospitals near the highway."""
    lats = [p["lat"] for p in points]
    lons = [p["lon"] for p in points]
    s, n = min(lats) - 0.01, max(lats) + 0.01
    w, e = min(lons) - 0.01, max(lons) + 0.01

    query = f"""
    [out:json][timeout:35];
    (
      node["place"~"^(village|town|hamlet|suburb)$"]({s},{w},{n},{e});
      way["landuse"~"^(residential|commercial|retail)$"]({s},{w},{n},{e});
      node["amenity"~"^(school|college|hospital|marketplace)$"]({s},{w},{n},{e});
    );
    out center tags;
    """

    elements = []
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            print(f"  -> Querying settlements via {endpoint.split('/')[2]}...")
            resp = requests.post(endpoint, data={"data": query}, headers=HEADERS, timeout=35)
            if resp.status_code == 200:
                elements = resp.json().get("elements", [])
                break
            print(f"     Mirror returned HTTP {resp.status_code}, trying next...")
        except requests.RequestException as exc:
            print(f"     Mirror skipped ({exc}), trying next...")
        time.sleep(1.0)

    if not elements:
        print("  -> Warning: Overpass settlements unavailable right now; continuing with geometry + DEM.")
        return []

    ref_pts = [points[0]]
    for pt in points[1:]:
        if pt["dist_m"] - ref_pts[-1]["dist_m"] >= 200.0:
            ref_pts.append(pt)
    ref_pts.append(points[-1])

    settlements = []
    seen_keys = set()
    for el in elements:
        tags = el.get("tags", {})
        if "lat" in el and "lon" in el:
            lat, lon = el["lat"], el["lon"]
        elif "center" in el:
            lat, lon = el["center"]["lat"], el["center"]["lon"]
        else:
            continue

        best_d = float("inf")
        best_km = 0.0
        for rpt in ref_pts:
            if abs(lat - rpt["lat"]) > 0.008 or abs(lon - rpt["lon"]) > 0.008:
                continue
            d = haversine_m(lat, lon, rpt["lat"], rpt["lon"])
            if d < best_d:
                best_d = d
                best_km = rpt["dist_m"] / 1000.0

        if best_d <= max_dist_m:
            kind = tags.get("place") or tags.get("amenity") or tags.get("landuse") or "settlement"
            name = tags.get("name") or f"Unnamed {kind.title()}"
            dedup_key = (round(lat, 3), round(lon, 3), kind)
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)
            settlements.append(
                {
                    "name": name,
                    "kind": kind,
                    "lat": round(lat, 6),
                    "lon": round(lon, 6),
                    "corridor_km": round(best_km, 2),
                    "offset_m": round(best_d, 1),
                }
            )

    settlements.sort(key=lambda x: x["corridor_km"])
    return settlements


def fetch_corridor_live(
    start: list[float],
    end: list[float],
    meta: dict | None = None,
) -> dict:
    """Fetch any custom Indian highway stretch live (OSM + Copernicus DEM + settlements)."""
    points = fetch_osm_route_geometry(start, end)
    points = attach_elevation(points)
    settlements = fetch_nearby_settlements(points)

    elevs = [p["elev_m"] for p in points]
    corridor_meta = meta or {
        "id": "custom_corridor",
        "highway": "Custom Stretch",
        "name": f"Custom Scan ({start[0]:.3f},{start[1]:.3f} -> {end[0]:.3f},{end[1]:.3f})",
        "region": "India (Live OSM Scan)",
        "hazard_profile": "On-demand geometry, slope, and village ribbon audit",
        "start": start,
        "end": end,
        "design_speed_kmh": 90,
        "lanes": 4,
    }

    return {
        "corridor": corridor_meta,
        "fetched_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "source": "OpenStreetMap (OSRM + Overpass) & Open-Meteo Copernicus DEM",
        "stats": {
            "length_km": round(points[-1]["dist_m"] / 1000.0, 2),
            "raw_nodes": len(points),
            "min_elev_m": round(min(elevs), 1),
            "max_elev_m": round(max(elevs), 1),
            "nearby_settlements": len(settlements),
        },
        "points": points,
        "settlements": settlements,
    }


def fetch_and_cache_corridor(corridor_id: str, force_refresh: bool = False) -> dict:
    if corridor_id not in PRESET_CORRIDORS:
        raise ValueError(f"Unknown corridor_id: {corridor_id}")

    cache_file = DATA_DIR / f"{corridor_id}.json"
    if cache_file.exists() and not force_refresh:
        print(f"  [SKIP] Using existing cache: {cache_file.name}")
        return json.loads(cache_file.read_text(encoding="utf-8"))

    meta = PRESET_CORRIDORS[corridor_id]
    print(f"\n[VEGANK Fetcher] Pulling {meta['name']}...")
    payload = fetch_corridor_live(meta["start"], meta["end"], meta=meta)

    cache_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(
        f"  [OK] Cached {cache_file.name}: {payload['stats']['length_km']} km | "
        f"{payload['stats']['raw_nodes']} nodes | "
        f"Elev {payload['stats']['min_elev_m']}m-{payload['stats']['max_elev_m']}m | "
        f"{payload['stats']['nearby_settlements']} settlements"
    )
    return payload


if __name__ == "__main__":
    for cid in PRESET_CORRIDORS:
        fetch_and_cache_corridor(cid, force_refresh=False)
    print("\nAll 3 VEGANK highway corridors cached successfully in backend/data/.")