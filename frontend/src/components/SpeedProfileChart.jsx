import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ReferenceDot,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

function SpeedTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload;
  return (
    <div className="rounded border border-zinc-700 bg-zinc-950/95 px-3 py-2 text-xs text-zinc-200 shadow-xl">
      <div className="mb-1 font-mono font-semibold text-white">Chainage Km {d.km}</div>
      <div className="space-y-0.5 font-mono text-[11px]">
        <div className="text-zinc-200">Approach V85: {d.v85_kmh} km/h</div>
        <div className="text-zinc-400">Safe Speed: {d.v_safe_kmh} km/h</div>
        <div className={d.delta_v85 >= 20 ? "text-red-400 font-semibold" : "text-amber-400"}>
          ΔV85 Gap: +{d.delta_v85} km/h
        </div>
        <div className="border-t border-zinc-800 pt-1 text-zinc-400">
          Elev: {d.elev_m} m · Grade: {d.grade_pct}% · R: {d.radius_m >= 2000 ? "Tangent" : `${d.radius_m} m`}
        </div>
      </div>
    </div>
  );
}

export default function SpeedProfileChart({ audit, selectedTrap }) {
  if (!audit?.profile?.length) return null;

  return (
    <div className="rounded-lg border border-zinc-800 bg-zinc-950 p-4 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="font-serif-editorial text-base font-bold tracking-wide text-white">
            Speed Discrepancy &amp; Terrain Elevation Profile
          </h3>
          <p className="text-xs text-zinc-400">
            Predicted driver approach speed (V85) vs. IRC:73 physics-safe speed along corridor chainage
          </p>
        </div>
        <div className="flex items-center gap-4 text-[11px] font-mono text-zinc-300">
          <span className="flex items-center gap-1.5">
            <span className="h-0.5 w-4 bg-white inline-block" /> V85 Approach
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-0.5 w-4 bg-red-500 inline-block" /> Safe Speed
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-amber-400 inline-block" /> Selected Trap
          </span>
        </div>
      </div>

      {/* Primary Speed Consistency Chart */}
      <div className="h-52 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={audit.profile} margin={{ top: 8, right: 12, left: -14, bottom: 0 }}>
            <CartesianGrid stroke="#27272a" strokeDasharray="3 3" />
            <XAxis
              dataKey="km"
              type="number"
              domain={["dataMin", "dataMax"]}
              stroke="#71717a"
              tick={{ fill: "#a1a1aa", fontSize: 10 }}
              tickFormatter={(v) => `${v} km`}
            />
            <YAxis
              domain={[15, 115]}
              stroke="#71717a"
              tick={{ fill: "#a1a1aa", fontSize: 10 }}
              unit=" km/h"
            />
            <Tooltip content={<SpeedTooltip />} />
            <Line
              type="monotone"
              dataKey="v85_kmh"
              stroke="#f4f4f5"
              strokeWidth={1.8}
              dot={false}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="v_safe_kmh"
              stroke="#ef4444"
              strokeWidth={1.8}
              dot={false}
              isAnimationActive={false}
            />
            {selectedTrap && (
              <ReferenceDot
                x={selectedTrap.km}
                y={selectedTrap.v_safe_mid_kmh}
                r={5.5}
                fill="#f59e0b"
                stroke="#ffffff"
                strokeWidth={2}
              />
            )}
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Copernicus DEM Elevation Strip */}
      <div>
        <div className="mb-1 flex items-center justify-between text-[11px] font-mono text-zinc-400">
          <span>COPERNICUS DEM ELEVATION PROFILE (METERS ASL)</span>
          <span>
            Min {Math.min(...audit.profile.map((p) => p.elev_m))} m → Max{" "}
            {Math.max(...audit.profile.map((p) => p.elev_m))} m
          </span>
        </div>
        <div className="h-24 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={audit.profile} margin={{ top: 4, right: 12, left: -14, bottom: 0 }}>
              <defs>
                <linearGradient id="elevMono" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#a1a1aa" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#a1a1aa" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="#18181b" strokeDasharray="2 2" />
              <XAxis dataKey="km" hide />
              <YAxis stroke="#52525b" tick={{ fill: "#71717a", fontSize: 10 }} unit="m" />
              <Area
                type="monotone"
                dataKey="elev_m"
                stroke="#a1a1aa"
                strokeWidth={1.4}
                fill="url(#elevMono)"
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}