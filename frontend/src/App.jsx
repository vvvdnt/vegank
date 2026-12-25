import { useEffect, useState } from "react";
import {
  AlertTriangle,
  Compass,
  Crosshair,
  IndianRupee,
  Info,
  Loader2,
  MapPin,
  Radar,
  Route,
  ShieldAlert,
} from "lucide-react";

import CorridorMap from "./components/CorridorMap";
import OpticalBarPreview from "./components/OpticalBarPreview";
import SpeedProfileChart from "./components/SpeedProfileChart";

const API_BASE = "http://127.0.0.1:8000";

export default function App() {
  const [corridors, setCorridors] = useState([]);
  const [activeId, setActiveId] = useState("nh66_ghat");
  const [audit, setAudit] = useState(null);
  const [selectedTrap, setSelectedTrap] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showLimitations, setShowLimitations] = useState(false);

  // Live Custom Highway Scan State
  const [showCustomForm, setShowCustomForm] = useState(false);
  const [pickMode, setPickMode] = useState(false);
  const [customForm, setCustomForm] = useState({
    highway: "NH-66 / Custom",
    start_lat: "18.7557",
    start_lon: "73.4091",
    end_lat: "18.8025",
    end_lon: "73.3283",
    design_speed_kmh: 80,
    lanes: 4,
  });

  // Load preset corridor list on startup
  useEffect(() => {
    fetch(`${API_BASE}/api/corridors`)
      .then((res) => res.json())
      .then((data) => setCorridors(data))
      .catch(() => setError("Cannot reach VEGANK API on port 8000. Ensure uvicorn is running."));
  }, []);

  // Fetch audit whenever a preset tab is selected
  useEffect(() => {
    if (activeId === "custom_live") return;
    let cancelled = false;
    setLoading(true);
    setError("");

    fetch(`${API_BASE}/api/audit/${activeId}`)
      .then(async (res) => {
        if (!res.ok) throw new Error(await res.text());
        return res.json();
      })
      .then((data) => {
        if (cancelled) return;
        setAudit(data);
        setSelectedTrap(data.traps?.[0] || null);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || "Failed to audit corridor.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [activeId]);

  const handleMapPick = (lat, lon) => {
    setCustomForm((prev) => {
      if (!prev._pickedStart) {
        return { ...prev, start_lat: String(lat), start_lon: String(lon), _pickedStart: true };
      }
      setPickMode(false);
      return { ...prev, end_lat: String(lat), end_lon: String(lon), _pickedStart: false };
    });
  };

  const runCustomScan = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    setPickMode(false);

    try {
      const res = await fetch(`${API_BASE}/api/audit/custom`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          highway: customForm.highway || "Custom NH/SH",
          start_lat: parseFloat(customForm.start_lat),
          start_lon: parseFloat(customForm.start_lon),
          end_lat: parseFloat(customForm.end_lat),
          end_lon: parseFloat(customForm.end_lon),
          design_speed_kmh: Number(customForm.design_speed_kmh),
          lanes: Number(customForm.lanes),
        }),
      });
      if (!res.ok) {
        const msg = await res.json().catch(() => ({ detail: "Custom scan failed." }));
        throw new Error(msg.detail || "Custom scan failed.");
      }
      const data = await res.json();
      setActiveId("custom_live");
      setAudit(data);
      setSelectedTrap(data.traps?.[0] || null);
      setShowCustomForm(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const summary = audit?.summary;
  const totalSavingsPct = summary?.radar_alternative_inr
    ? ((1 - summary.total_calming_cost_inr / summary.radar_alternative_inr) * 100).toFixed(1)
    : "0.0";

  return (
    <div className="min-h-screen bg-[#09090b] text-zinc-100">
      {/* Top Command Bar */}
      <header className="sticky top-0 z-50 border-b border-zinc-800 bg-[#09090b]/95 backdrop-blur">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-4 px-5 py-3.5">
          <div className="flex items-center gap-3.5">
            <div className="flex h-9 w-9 items-center justify-center rounded border border-zinc-200 bg-zinc-950 font-serif-editorial text-lg font-bold text-white">
              V
            </div>
            <div>
              <div className="flex items-center gap-2.5">
                <h1 className="font-serif-editorial text-xl font-bold tracking-wider text-white">
                  VEGANK
                </h1>
                <span className="rounded border border-zinc-700 bg-zinc-900 px-2 py-0.5 font-mono text-[10px] uppercase tracking-widest text-zinc-300">
                  Zero-Hardware Highway Auditor
                </span>
              </div>
              <p className="text-[11px] text-zinc-400">
                IRC:73 / Lamm ΔV85 Speed-Trap Detection &amp; IRC:35-2015 Optical Calming Blueprints
              </p>
            </div>
          </div>

          {/* Corridor Preset Selector + Custom Scan Trigger */}
          <div className="flex flex-wrap items-center gap-2">
            {corridors.map((c) => {
              const active = activeId === c.id;
              return (
                <button
                  key={c.id}
                  onClick={() => {
                    setShowCustomForm(false);
                    setPickMode(false);
                    setActiveId(c.id);
                  }}
                  className={`rounded px-3 py-1.5 text-xs font-medium transition cursor-pointer ${
                    active
                      ? "bg-white text-zinc-950 font-semibold"
                      : "border border-zinc-800 bg-zinc-950 text-zinc-300 hover:border-zinc-600 hover:text-white"
                  }`}
                >
                  {c.highway} · {c.id === "nh66_ghat" ? "Ghat" : c.id === "nh16_odisha" ? "Odisha" : "Khambatki"}
                </button>
              );
            })}

            <button
              onClick={() => setShowCustomForm((v) => !v)}
              className={`flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-medium transition cursor-pointer ${
                showCustomForm || activeId === "custom_live"
                  ? "border border-zinc-200 bg-zinc-900 text-white"
                  : "border border-zinc-700 bg-zinc-950 text-zinc-300 hover:border-zinc-500 hover:text-white"
              }`}
            >
              <Crosshair className="h-3.5 w-3.5" />
              Scan Any Highway
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1440px] space-y-5 px-5 py-5">
        {/* Live Custom Highway Scanner Drawer */}
        {showCustomForm && (
          <form
            onSubmit={runCustomScan}
            className="rounded-lg border border-zinc-700 bg-zinc-950 p-4 space-y-3"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="font-serif-editorial text-base font-bold text-white">
                  Live On-Demand Corridor Audit (OpenStreetMap + Copernicus DEM)
                </h2>
                <p className="text-xs text-zinc-400">
                  Enter any Indian highway start/end GPS coordinates—or click "Pick on Map" and tap two points on the map below (default loaded: Mumbai–Pune Expressway Bor Ghat).
                </p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setCustomForm((p) => ({ ...p, _pickedStart: false }));
                  setPickMode((m) => !m);
                }}
                className={`rounded px-3 py-1.5 text-xs font-medium cursor-pointer ${
                  pickMode
                    ? "bg-amber-400 text-zinc-950 font-semibold"
                    : "border border-zinc-700 bg-zinc-900 text-zinc-200 hover:border-zinc-500"
                }`}
              >
                {pickMode ? "Cancel Map Pick" : "Pick Start & End on Map"}
              </button>
            </div>

            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-7">
              <label className="text-[11px] text-zinc-400">
                Highway Name
                <input
                  value={customForm.highway}
                  onChange={(e) => setCustomForm({ ...customForm, highway: e.target.value })}
                  className="mt-1 w-full rounded border border-zinc-800 bg-zinc-900 px-2.5 py-1.5 text-xs text-white"
                />
              </label>
              <label className="text-[11px] text-zinc-400">
                Start Lat
                <input
                  value={customForm.start_lat}
                  onChange={(e) => setCustomForm({ ...customForm, start_lat: e.target.value })}
                  className="mt-1 w-full rounded border border-zinc-800 bg-zinc-900 px-2.5 py-1.5 font-mono text-xs text-white"
                />
              </label>
              <label className="text-[11px] text-zinc-400">
                Start Lon
                <input
                  value={customForm.start_lon}
                  onChange={(e) => setCustomForm({ ...customForm, start_lon: e.target.value })}
                  className="mt-1 w-full rounded border border-zinc-800 bg-zinc-900 px-2.5 py-1.5 font-mono text-xs text-white"
                />
              </label>
              <label className="text-[11px] text-zinc-400">
                End Lat
                <input
                  value={customForm.end_lat}
                  onChange={(e) => setCustomForm({ ...customForm, end_lat: e.target.value })}
                  className="mt-1 w-full rounded border border-zinc-800 bg-zinc-900 px-2.5 py-1.5 font-mono text-xs text-white"
                />
              </label>
              <label className="text-[11px] text-zinc-400">
                End Lon
                <input
                  value={customForm.end_lon}
                  onChange={(e) => setCustomForm({ ...customForm, end_lon: e.target.value })}
                  className="mt-1 w-full rounded border border-zinc-800 bg-zinc-900 px-2.5 py-1.5 font-mono text-xs text-white"
                />
              </label>
              <label className="text-[11px] text-zinc-400">
                Design Speed (km/h)
                <input
                  type="number"
                  min={40}
                  max={120}
                  value={customForm.design_speed_kmh}
                  onChange={(e) => setCustomForm({ ...customForm, design_speed_kmh: e.target.value })}
                  className="mt-1 w-full rounded border border-zinc-800 bg-zinc-900 px-2.5 py-1.5 font-mono text-xs text-white"
                />
              </label>
              <div className="flex items-end">
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full rounded bg-white px-3 py-1.5 text-xs font-semibold text-zinc-950 hover:bg-zinc-200 disabled:opacity-50 cursor-pointer"
                >
                  {loading ? "Scanning..." : "Run Live Audit"}
                </button>
              </div>
            </div>
          </form>
        )}

        {/* Error Banner */}
        {error && (
          <div className="flex items-center gap-2 rounded-lg border border-red-900/70 bg-red-950/40 px-4 py-3 text-xs text-red-200">
            <AlertTriangle className="h-4 w-4 shrink-0 text-red-400" />
            <span>{error}</span>
          </div>
        )}

        {/* Active Corridor Context & KPI Strip */}
        {audit && summary && (
          <>
            <div className="flex flex-wrap items-end justify-between gap-3 border-b border-zinc-800/80 pb-3">
              <div>
                <div className="font-mono text-[11px] uppercase tracking-wider text-zinc-400">
                  {audit.corridor.region} · {audit.source}
                </div>
                <h2 className="font-serif-editorial text-2xl font-bold text-white">
                  {audit.corridor.name}
                </h2>
                <p className="text-xs text-zinc-400">{audit.corridor.hazard_profile}</p>
              </div>
              <button
                onClick={() => setShowLimitations((v) => !v)}
                className="flex items-center gap-1.5 rounded border border-zinc-800 bg-zinc-950 px-3 py-1.5 text-xs text-zinc-300 hover:border-zinc-600 hover:text-white cursor-pointer"
              >
                <Info className="h-3.5 w-3.5" />
                {showLimitations ? "Hide Engineering Caveats" : "Engineering Assumptions & Limits"}
              </button>
            </div>

            {showLimitations && (
              <div className="rounded-lg border border-zinc-800 bg-zinc-950 p-4 space-y-2">
                <div className="font-serif-editorial text-sm font-bold text-white">
                  Honest Engineering Limitations &amp; Mandatory 10-Minute Field Verification
                </div>
                <ul className="list-disc pl-5 space-y-1 text-xs text-zinc-300">
                  {audit.engineering_limitations.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              </div>
            )}

            {/* 4-Card Telemetry Strip */}
            <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
              <div className="rounded-lg border border-zinc-800 bg-zinc-950 p-4">
                <div className="flex items-center justify-between text-[11px] font-mono text-zinc-400">
                  <span>AUDITED CORRIDOR</span>
                  <Route className="h-4 w-4 text-zinc-500" />
                </div>
                <div className="mt-1.5 font-mono text-2xl font-bold text-white">
                  {summary.length_km} km
                </div>
                <div className="mt-0.5 text-[11px] text-zinc-500">
                  {summary.raw_osm_nodes} OSM nodes · {summary.settlements_detected} mapped settlements
                </div>
              </div>

              <div className="rounded-lg border border-zinc-800 bg-zinc-950 p-4">
                <div className="flex items-center justify-between text-[11px] font-mono text-zinc-400">
                  <span>GEOMETRY SPEED-TRAPS</span>
                  <ShieldAlert className="h-4 w-4 text-red-500" />
                </div>
                <div className="mt-1.5 font-mono text-2xl font-bold text-white">
                  {summary.traps_found} Sites
                </div>
                <div className="mt-0.5 text-[11px] text-red-400">
                  {summary.critical_count} Critical (ΔV85 ≥ 25) · {summary.high_count} High
                </div>
              </div>

              <div className="rounded-lg border border-zinc-800 bg-zinc-950 p-4">
                <div className="flex items-center justify-between text-[11px] font-mono text-zinc-400">
                  <span>PEAK SPEED DISCREPANCY</span>
                  <Radar className="h-4 w-4 text-amber-400" />
                </div>
                <div className="mt-1.5 font-mono text-2xl font-bold text-amber-400">
                  +{summary.max_delta_v85_kmh} km/h
                </div>
                <div className="mt-0.5 text-[11px] text-zinc-500">
                  Lamm Class III Failure threshold: ≥ 20 km/h
                </div>
              </div>

              <div className="rounded-lg border border-zinc-800 bg-zinc-950 p-4">
                <div className="flex items-center justify-between text-[11px] font-mono text-zinc-400">
                  <span>CORRIDOR CALMING BOQ</span>
                  <IndianRupee className="h-4 w-4 text-emerald-400" />
                </div>
                <div className="mt-1.5 font-mono text-2xl font-bold text-white">
                  ₹{summary.total_calming_cost_inr.toLocaleString("en-IN")}
                </div>
                <div className="mt-0.5 text-[11px] text-emerald-400">
                  {totalSavingsPct}% cheaper than ₹{(summary.radar_alternative_inr / 100000).toFixed(0)}L radar gantries
                </div>
              </div>
            </div>
          </>
        )}

        {/* Loading Overlay */}
        {loading && (
          <div className="flex items-center justify-center gap-2.5 rounded-lg border border-zinc-800 bg-zinc-950 py-16 text-sm text-zinc-300">
            <Loader2 className="h-4 w-4 animate-spin text-white" />
            Running spline smoothing, Copernicus DEM slope extraction &amp; ΔV85 audit...
          </div>
        )}

        {/* Main 12-Column Workspace */}
        {!loading && audit && (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
            {/* Left 8 Columns: Interactive Map + Speed/Elevation Charts */}
            <div className="space-y-5 lg:col-span-8">
              <CorridorMap
                audit={audit}
                selectedTrap={selectedTrap}
                onSelectTrap={setSelectedTrap}
                pickMode={pickMode}
                customPoints={
                  showCustomForm
                    ? {
                        start: [parseFloat(customForm.start_lat), parseFloat(customForm.start_lon)],
                        end: [parseFloat(customForm.end_lat), parseFloat(customForm.end_lon)],
                      }
                    : null
                }
                onMapPick={handleMapPick}
              />

              <SpeedProfileChart audit={audit} selectedTrap={selectedTrap} />
            </div>

            {/* Right 4 Columns: Trap Inspector + Flagged Sites Queue */}
            <div className="space-y-4 lg:col-span-4">
              {/* Selected Trap Detailed Engineering Inspector */}
              {selectedTrap && (
                <div className="rounded-lg border border-zinc-700 bg-zinc-950 p-4 space-y-4">
                  <div className="flex items-start justify-between gap-2 border-b border-zinc-800 pb-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-bold text-white">
                          {selectedTrap.trap_id}
                        </span>
                        <span
                          className={`rounded px-1.5 py-0.5 font-mono text-[10px] font-bold ${
                            selectedTrap.severity === "CRITICAL"
                              ? "bg-red-500/20 text-red-400 border border-red-500/40"
                              : "bg-amber-500/20 text-amber-300 border border-amber-500/40"
                          }`}
                        >
                          {selectedTrap.severity}
                        </span>
                      </div>
                      <h3 className="mt-1 font-serif-editorial text-lg font-bold text-white">
                        {selectedTrap.trap_type}
                      </h3>
                      <div className="mt-0.5 flex items-center gap-1 text-[11px] font-mono text-zinc-400">
                        <MapPin className="h-3 w-3" />
                        Km {selectedTrap.km} · {selectedTrap.lat.toFixed(4)}°N, {selectedTrap.lon.toFixed(4)}°E
                      </div>
                    </div>
                  </div>

                  {/* Physics & IRC:73 Metrics */}
                  <div className="grid grid-cols-2 gap-2 font-mono text-xs">
                    <div className="rounded border border-zinc-800 bg-zinc-900/40 p-2.5">
                      <div className="text-[10px] text-zinc-500">APPROACH → SAFE</div>
                      <div className="mt-0.5 font-bold text-white">
                        {selectedTrap.v85_approach_kmh} → {selectedTrap.v_safe_mid_kmh} km/h
                      </div>
                      <div className="text-[10px] text-red-400">
                        ΔV85: +{selectedTrap.delta_v85_kmh} km/h
                      </div>
                    </div>
                    <div className="rounded border border-zinc-800 bg-zinc-900/40 p-2.5">
                      <div className="text-[10px] text-zinc-500">BANKING BAND (e=0..7%)</div>
                      <div className="mt-0.5 font-bold text-zinc-200">
                        {selectedTrap.v_safe_band_kmh[0]}–{selectedTrap.v_safe_band_kmh[1]} km/h
                      </div>
                      <div className="text-[10px] text-zinc-500">IRC:73 sensitivity range</div>
                    </div>
                    <div className="rounded border border-zinc-800 bg-zinc-900/40 p-2.5">
                      <div className="text-[10px] text-zinc-500">RADIUS / GRADE</div>
                      <div className="mt-0.5 font-bold text-zinc-200">
                        {selectedTrap.radius_m >= 2000 ? "Straight" : `R ${selectedTrap.radius_m} m`} · {selectedTrap.grade_pct}%
                      </div>
                      <div className="text-[10px] text-zinc-500">Elev {selectedTrap.elev_m} m ASL</div>
                    </div>
                    <div className="rounded border border-zinc-800 bg-zinc-900/40 p-2.5">
                      <div className="text-[10px] text-zinc-500">OSM CONFIDENCE</div>
                      <div className="mt-0.5 font-bold text-zinc-200">
                        {selectedTrap.data_confidence.split(" ")[0]}
                      </div>
                      <div className="text-[10px] text-zinc-500">
                        ~{selectedTrap.osm_node_gap_m} m node spacing
                      </div>
                    </div>
                  </div>

                  {selectedTrap.nearest_settlement && (
                    <div className="flex items-center gap-2 rounded border border-zinc-800 bg-zinc-900/60 px-3 py-2 text-xs text-zinc-300">
                      <Compass className="h-3.5 w-3.5 text-zinc-400 shrink-0" />
                      <span>
                        Ribbon Friction: <strong className="text-white">{selectedTrap.nearest_settlement}</strong>{" "}
                        ({selectedTrap.settlement_kind})
                      </span>
                    </div>
                  )}

                  {/* Optical Speed-Bar Preview + 1-Click PDF Export */}
                  <OpticalBarPreview
                    apiBase={API_BASE}
                    corridorId={audit.corridor.id}
                    trap={selectedTrap}
                  />
                </div>
              )}

              {/* Flagged Corridor Traps Queue */}
              <div className="rounded-lg border border-zinc-800 bg-zinc-950 p-3.5">
                <div className="mb-2.5 flex items-center justify-between">
                  <h3 className="font-serif-editorial text-sm font-bold text-white">
                    Flagged Corridor Speed-Traps ({audit.traps.length})
                  </h3>
                  <span className="font-mono text-[10px] text-zinc-500">CLICK TO INSPECT</span>
                </div>

                <div className="max-h-[300px] space-y-1.5 overflow-y-auto pr-1">
                  {audit.traps.map((t) => {
                    const active = selectedTrap?.trap_id === t.trap_id;
                    return (
                      <button
                        key={t.trap_id}
                        onClick={() => setSelectedTrap(t)}
                        className={`w-full rounded border px-3 py-2 text-left transition cursor-pointer ${
                          active
                            ? "border-white bg-zinc-900"
                            : "border-zinc-800/90 bg-zinc-950 hover:border-zinc-700 hover:bg-zinc-900/50"
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-mono text-xs font-bold text-white">
                            {t.trap_id} <span className="font-normal text-zinc-400">@ Km {t.km}</span>
                          </span>
                          <span className="font-mono text-xs font-bold text-red-400">
                            +{t.delta_v85_kmh} km/h
                          </span>
                        </div>
                        <div className="mt-0.5 flex items-center justify-between text-[11px] text-zinc-400">
                          <span className="truncate pr-2">
                            {t.nearest_settlement ? `${t.trap_type} · ${t.nearest_settlement}` : t.trap_type}
                          </span>
                          <span className="font-mono text-zinc-500 shrink-0">
                            ₹{t.calming.total_cost_inr.toLocaleString("en-IN")}
                          </span>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}