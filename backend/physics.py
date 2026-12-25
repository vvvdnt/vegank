import math
from typing import Any
import numpy as np
from scipy.ndimage import gaussian_filter1d

from corridors import PRESET_CORRIDORS
from fetcher import fetch_and_cache_corridor

# IRC:73 & IRC:35-2015 Engineering Constants
IRC_SIDE_FRICTION = 0.15          # Standard IRC:73 design lateral friction factor (f)
E_LOW = 0.00                      # Worst-case flat / adverse camber assumption
E_MID = 0.04                      # Realistic rural highway superelevation
E_HIGH = 0.07                     # IRC:73 maximum plain/rolling superelevation
THERMOPLASTIC_RATE_INR_SQM = 600  # Indian PWD SOR approx rate (2.5-3.0mm w/ glass beads)
MOBILIZATION_COST_INR = 2500      # Primer, cones, stencil setup per site
BAR_WIDTH_M = 0.30                # IRC:35-2015 standard Transverse Bar Marking width (300 mm)


def compute_logarithmic_bars(
    v_approach_kmh: float,
    v_safe_kmh: float,
    lanes: int = 4,
) -> dict[str, Any]:
    """
    Generate an IRC:35-2015 Logarithmic Optical Speed-Bar (TBM) layout.
    Bars are spaced for a constant perceived crossing frequency (~1.6 Hz) under
    smooth perceptual deceleration, creating an illusion of acceleration if
    the driver does not slow down.
    """
    v0 = max(v_approach_kmh, v_safe_kmh + 10.0) / 3.6  # m/s
    vf = max(25.0, v_safe_kmh) / 3.6                   # m/s

    # Target comfortable perceptual deceleration (m/s^2), clamped so zone fits 65m-210m
    raw_len = (v0**2 - vf**2) / (2.0 * 1.35)
    zone_length_m = float(np.clip(raw_len, 65.0, 210.0))
    decel = (v0**2 - vf**2) / (2.0 * zone_length_m)
    duration_s = (v0 - vf) / max(decel, 0.2)

    # Target ~1.6 bars/sec, keeping practical PWD count between 8 and 18 bars
    num_bars = int(np.clip(round(duration_s * 1.6) + 1, 8, 18))
    times = np.linspace(0.0, duration_s, num_bars)
    positions_m = [round(float(v0 * t - 0.5 * decel * (t**2)), 2) for t in times]
    spacings_m = [
        round(positions_m[i + 1] - positions_m[i], 2)
        for i in range(len(positions_m) - 1)
    ]

    # Painted across approach half-carriageway (e.g. 2 lanes = 7.0 m on 4-lane NH)
    approach_lanes = max(1, lanes // 2)
    carriageway_width_m = round(approach_lanes * 3.5, 1)

    paint_area_sqm = round(num_bars * BAR_WIDTH_M * carriageway_width_m, 2)
    paint_cost_inr = int(round(paint_area_sqm * THERMOPLASTIC_RATE_INR_SQM))
    total_cost_inr = paint_cost_inr + MOBILIZATION_COST_INR

    # Literature-backed perceptual speed reduction (TRL/FHWA/IRC: ~12-18% approach drop)
    expected_drop_kmh = round(min(v_approach_kmh - v_safe_kmh, v_approach_kmh * 0.16), 1)
    radar_alt_cost_inr = 1000000  # ₹10 Lakh typical highway speed-radar gantry

    return {
        "standard": "IRC:35-2015 (Transverse Bar Markings)",
        "num_bars": num_bars,
        "bar_width_mm": int(BAR_WIDTH_M * 1000),
        "thickness_mm": 3.0,
        "zone_length_m": round(zone_length_m, 1),
        "approach_width_m": carriageway_width_m,
        "target_decel_ms2": round(decel, 2),
        "first_gap_m": spacings_m[0] if spacings_m else 0.0,
        "last_gap_m": spacings_m[-1] if spacings_m else 0.0,
        "bar_positions_m": positions_m,
        "bar_spacings_m": spacings_m,
        "paint_area_sqm": paint_area_sqm,
        "paint_cost_inr": paint_cost_inr,
        "mobilization_inr": MOBILIZATION_COST_INR,
        "total_cost_inr": total_cost_inr,
        "cost_savings_pct": round((1.0 - total_cost_inr / radar_alt_cost_inr) * 100.0, 2),
        "expected_speed_drop_kmh": expected_drop_kmh,
    }


def analyze_corridor(raw_data: dict[str, Any]) -> dict[str, Any]:
    """Run spline smoothing, curvature/slope audit, Delta-V85 detection, and calming generation."""
    meta = raw_data["corridor"]
    pts = raw_data["points"]
    settlements = raw_data.get("settlements", [])

    if len(pts) < 10:
        raise ValueError("Corridor has too few geometry nodes to audit.")

    design_speed = float(meta.get("design_speed_kmh", 90))
    lanes = int(meta.get("lanes", 4))

    # 1. Deduplicate strictly increasing distance stations
    s_raw, lat_raw, lon_raw, elev_raw = [], [], [], []
    for p in pts:
        if not s_raw or p["dist_m"] > s_raw[-1] + 0.5:
            s_raw.append(float(p["dist_m"]))
            lat_raw.append(float(p["lat"]))
            lon_raw.append(float(p["lon"]))
            elev_raw.append(float(p.get("elev_m", 0.0)))

    s_raw = np.array(s_raw)
    lat_raw = np.array(lat_raw)
    lon_raw = np.array(lon_raw)
    elev_raw = np.array(elev_raw)
    total_m = float(s_raw[-1])

    # 2. Local planar projection (meters) + uniform 15 m resampling
    lat0 = float(np.mean(lat_raw))
    lon0 = float(np.mean(lon_raw))
    m_per_deg_lat = 111320.0
    m_per_deg_lon = 111320.0 * math.cos(math.radians(lat0))

    x_raw = (lon_raw - lon0) * m_per_deg_lon
    y_raw = (lat_raw - lat0) * m_per_deg_lat

    ds = 15.0
    s_grid = np.arange(0.0, total_m, ds)
    x_uni = np.interp(s_grid, s_raw, x_raw)
    y_uni = np.interp(s_grid, s_raw, y_raw)
    lat_uni = np.interp(s_grid, s_raw, lat_raw)
    lon_uni = np.interp(s_grid, s_raw, lon_raw)
    elev_uni = np.interp(s_grid, s_raw, elev_raw)

    # Smooth jagged OSM chords (sigma=2.0 -> ~30 m) and 90 m DEM elevation (sigma=5.0 -> ~75 m)
    x_s = gaussian_filter1d(x_uni, sigma=2.0, mode="nearest")
    y_s = gaussian_filter1d(y_uni, sigma=2.0, mode="nearest")
    elev_s = gaussian_filter1d(elev_uni, sigma=5.0, mode="nearest")

    # 3. Planar horizontal curvature kappa -> radius R (meters)
    dx = np.gradient(x_s, ds)
    dy = np.gradient(y_s, ds)
    ddx = np.gradient(dx, ds)
    ddy = np.gradient(dy, ds)
    denom = np.power(dx**2 + dy**2, 1.5) + 1e-9
    kappa = np.abs(dx * ddy - dy * ddx) / denom
    radius_m = np.where(kappa > 1e-4, 1.0 / kappa, 5000.0)
    radius_m = np.clip(radius_m, 25.0, 5000.0)

    # Downhill/uphill slope grade (%)
    grade_pct = np.clip(np.gradient(elev_s, ds) * 100.0, -14.0, 14.0)

    # 4. IRC:73 Safe Curve Speed across Superelevation Sensitivity Band
    def irc_curve_speed(r_arr: np.ndarray, e_val: float) -> np.ndarray:
        return np.minimum(design_speed, np.sqrt(127.0 * r_arr * (e_val + IRC_SIDE_FRICTION)))

    v_curve_low = irc_curve_speed(radius_m, E_LOW)
    v_curve_mid = irc_curve_speed(radius_m, E_MID)
    v_curve_high = irc_curve_speed(radius_m, E_HIGH)

    # Downhill braking/momentum penalty on steep descents (< -2.5%)
    downgrade_penalty = np.where(
        grade_pct < -2.5,
        np.minimum(16.0, np.abs(grade_pct + 2.5) * 2.6),
        0.0,
    )

    # 5. Village / Rural Ribbon Zone Friction & Safe Speed Cap
    km_grid = s_grid / 1000.0
    v_ribbon_cap = np.full_like(s_grid, design_speed)
    nearest_settlement: list[dict[str, Any] | None] = [None] * len(s_grid)

    for idx, km in enumerate(km_grid):
        nearby = [
            st for st in settlements
            if abs(st["corridor_km"] - km) <= 0.35 and st["offset_m"] <= 420.0
        ]
        if nearby:
            closest = min(nearby, key=lambda st: abs(st["corridor_km"] - km))
            nearest_settlement[idx] = closest
            high_risk_kind = any(
                st["kind"] in ("school", "college", "hospital", "marketplace", "town")
                for st in nearby
            )
            if high_risk_kind or len(nearby) >= 2:
                v_ribbon_cap[idx] = 48.0
            else:
                v_ribbon_cap[idx] = 58.0

    # Combined physics-safe speed at each 15 m station
    v_safe_low = np.clip(np.minimum(v_curve_low - downgrade_penalty, v_ribbon_cap), 22.0, design_speed)
    v_safe_mid = np.clip(np.minimum(v_curve_mid - downgrade_penalty, v_ribbon_cap), 25.0, design_speed)
    v_safe_high = np.clip(np.minimum(v_curve_high - downgrade_penalty, v_ribbon_cap), 28.0, design_speed)

    # 6. Predicted Driver Operating Speed (V85) via Forward Kinematics
    # Drivers accelerate on flat tangents up to free-flow speed (design + 8 km/h)
    # and react primarily to visible horizontal curvature (Lamm's operating model),
    # often underestimating hidden camber loss, steep descents, and unmarked ribbon zones.
    v_free_kmh = design_speed + 8.0
    v_perceived_kmh = np.clip(105.3 - (3717.0 / radius_m), 35.0, v_free_kmh)

    v85_kin = np.zeros_like(s_grid)
    v85_kin[0] = min(v_free_kmh, float(v_perceived_kmh[0]))
    a_acc = 0.65  # m/s^2 comfortable highway acceleration
    a_dec = 0.90  # m/s^2 casual unalerted deceleration

    for i in range(1, len(s_grid)):
        v_prev_ms = v85_kin[i - 1] / 3.6
        v_targ_ms = v_perceived_kmh[i] / 3.6
        if v_targ_ms > v_prev_ms:
            v_next_ms = min(v_targ_ms, math.sqrt(v_prev_ms**2 + 2.0 * a_acc * ds))
        else:
            v_next_ms = max(v_targ_ms, math.sqrt(max(0.0, v_prev_ms**2 - 2.0 * a_dec * ds)))
        v85_kin[i] = v_next_ms * 3.6

    # Approach speed = sustained 85th-percentile speed over the preceding 450 m (30 steps)
    lookback = 30
    v85_approach = np.array([
        float(np.percentile(v85_kin[max(0, i - lookback) : i + 1], 85))
        for i in range(len(s_grid))
    ])

    delta_v85 = np.maximum(0.0, v85_approach - v_safe_mid)

    # 7. Extract Distinct Geometry Trap Peaks (Lamm Threshold: Delta V85 >= 15 km/h)
    # Skip first/last 600 m (40 steps) to avoid urban town-entry start/end artifacts
    margin = min(40, len(s_grid) // 10)
    candidate_indices = [
        i for i in range(margin, len(s_grid) - margin)
        if delta_v85[i] >= 15.0
    ]

    # Sort highest Delta-V85 first and apply 1.4 km non-maximum suppression
    candidate_indices.sort(key=lambda i: float(delta_v85[i]), reverse=True)
    selected: list[int] = []
    min_sep_steps = int(1400.0 / ds)

    for idx in candidate_indices:
        if all(abs(idx - prev) >= min_sep_steps for prev in selected):
            selected.append(idx)
        if len(selected) >= 8:
            break

    # Sort final traps geographically along the corridor (Km 0 -> End)
    selected.sort()

    traps = []
    for trap_num, idx in enumerate(selected, start=1):
        dv = float(delta_v85[idx])
        rad = float(radius_m[idx])
        grd = float(grade_pct[idx])
        st = nearest_settlement[idx]

        # Classify Lamm Design Consistency Rating
        if dv >= 25.0:
            severity = "CRITICAL"
            lamm_class = "POOR (Class III - Immediate Calming Required)"
        elif dv >= 20.0:
            severity = "HIGH"
            lamm_class = "POOR (Class III - Design Consistency Failure)"
        else:
            severity = "MODERATE"
            lamm_class = "FAIR (Class II - Advisory Perceptual Treatment)"

        # Determine dominant physical cause
        is_curve = rad < 260.0
        is_steep_down = grd < -3.0
        is_ribbon = st is not None

        if is_curve and is_steep_down:
            trap_type = "Ghat Curve + Steep Downgrade"
        elif is_curve and is_ribbon:
            trap_type = "Blind Curve + Village Ribbon"
        elif is_ribbon:
            trap_type = "Rural Village Ribbon Zone"
        else:
            trap_type = "Sudden Geometry Speed-Trap"

        calming = compute_logarithmic_bars(
            v_approach_kmh=float(v85_approach[idx]),
            v_safe_kmh=float(v_safe_mid[idx]),
            lanes=lanes,
        )

        # Estimate raw OSM node spacing near this trap for honest sparsity check
        near_raw = s_raw[(s_raw >= s_grid[idx] - 300) & (s_raw <= s_grid[idx] + 300)]
        avg_node_gap_m = round(float(np.mean(np.diff(near_raw))), 1) if len(near_raw) >= 2 else 250.0
        data_confidence = "High" if avg_node_gap_m <= 90 else ("Moderate" if avg_node_gap_m <= 160 else "Low (Sparse OSM Nodes)")

        traps.append(
            {
                "trap_id": f"{meta['highway'].replace('-', '')}-T{trap_num:02d}",
                "rank": trap_num,
                "km": round(float(km_grid[idx]), 2),
                "lat": round(float(lat_uni[idx]), 6),
                "lon": round(float(lon_uni[idx]), 6),
                "elev_m": round(float(elev_s[idx]), 1),
                "trap_type": trap_type,
                "severity": severity,
                "lamm_class": lamm_class,
                "radius_m": round(rad, 1),
                "grade_pct": round(grd, 2),
                "v85_approach_kmh": round(float(v85_approach[idx]), 1),
                "v_safe_mid_kmh": round(float(v_safe_mid[idx]), 1),
                "v_safe_band_kmh": [
                    round(float(v_safe_low[idx]), 1),
                    round(float(v_safe_high[idx]), 1),
                ],
                "delta_v85_kmh": round(dv, 1),
                "nearest_settlement": st["name"] if st else None,
                "settlement_kind": st["kind"] if st else None,
                "osm_node_gap_m": avg_node_gap_m,
                "data_confidence": data_confidence,
                "calming": calming,
            }
        )

    # 8. Downsample corridor profile (~260 stations) for crisp React map + Recharts rendering
    step = max(1, len(s_grid) // 260)
    profile = []
    for i in range(0, len(s_grid), step):
        profile.append(
            {
                "km": round(float(km_grid[i]), 2),
                "lat": round(float(lat_uni[i]), 5),
                "lon": round(float(lon_uni[i]), 5),
                "elev_m": round(float(elev_s[i]), 1),
                "radius_m": round(float(min(radius_m[i], 2000.0)), 1),
                "grade_pct": round(float(grade_pct[i]), 2),
                "v85_kmh": round(float(v85_approach[i]), 1),
                "v_safe_kmh": round(float(v_safe_mid[i]), 1),
                "delta_v85": round(float(delta_v85[i]), 1),
            }
        )

    total_paint_cost = sum(t["calming"]["total_cost_inr"] for t in traps)
    radar_equivalent = len(traps) * 1000000
    avg_node_density = round(total_m / max(1, len(s_raw)), 1)

    return {
        "corridor": meta,
        "source": raw_data.get("source", "OpenStreetMap + Open-Meteo Copernicus DEM"),
        "fetched_at": raw_data.get("fetched_at"),
        "summary": {
            "length_km": round(total_m / 1000.0, 2),
            "raw_osm_nodes": len(s_raw),
            "avg_node_spacing_m": avg_node_density,
            "traps_found": len(traps),
            "critical_count": sum(1 for t in traps if t["severity"] == "CRITICAL"),
            "high_count": sum(1 for t in traps if t["severity"] == "HIGH"),
            "max_delta_v85_kmh": round(max((t["delta_v85_kmh"] for t in traps), default=0.0), 1),
            "total_calming_cost_inr": total_paint_cost,
            "radar_alternative_inr": radar_equivalent,
            "settlements_detected": len(settlements),
        },
        "traps": traps,
        "profile": profile,
        "settlements": settlements,
        "engineering_limitations": [
            "Superelevation (road banking e) cannot be measured from OSM or satellite DEMs; safe curve speeds report an explicit sensitivity band from e=0.00 (flat/adverse camber) to e=0.07 (IRC:73 max).",
            "OSM node sparsity on unmapped village tracks can under-sample tight bends; each flagged site reports local OSM vertex spacing and requires a 10-minute PWD field verification.",
            "Static geometry cannot detect temporary obstructions such as parked trucks, overgrown monsoon foliage, or faded shoulders.",
            "Thermoplastic optical speed bars lose contrast under heavy monsoon night glare and experience habituation among daily local commuters—best paired with standard IRC:67 warning signage.",
        ],
    }


if __name__ == "__main__":
    for cid in PRESET_CORRIDORS:
        raw = fetch_and_cache_corridor(cid, force_refresh=False)
        audit = analyze_corridor(raw)
        s = audit["summary"]
        print(f"\n=== {audit['corridor']['name']} ({s['length_km']} km) ===")
        print(
            f"Traps: {s['traps_found']} (Critical: {s['critical_count']}, High: {s['high_count']}) | "
            f"Max Delta-V85: {s['max_delta_v85_kmh']} km/h | "
            f"Total Paint Cost: Rs.{s['total_calming_cost_inr']:,} vs Radar Rs.{s['radar_alternative_inr']:,}"
        )
        for t in audit["traps"]:
            c = t["calming"]
            st_info = f" [{t['nearest_settlement']}]" if t["nearest_settlement"] else ""
            print(
                f"  {t['trap_id']} @ Km {t['km']:>5.2f} | {t['severity']:<8} | {t['trap_type']}{st_info} | "
                f"R={t['radius_m']}m, G={t['grade_pct']}% | V85={t['v85_approach_kmh']} -> Safe={t['v_safe_mid_kmh']} "
                f"(dV={t['delta_v85_kmh']}) | {c['num_bars']} bars ({c['first_gap_m']}m->{c['last_gap_m']}m), Rs.{c['total_cost_inr']:,}"
            )