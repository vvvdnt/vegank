import { Download, ExternalLink } from "lucide-react";

export default function OpticalBarPreview({ apiBase, corridorId, trap }) {
  if (!trap) return null;

  const { calming } = trap;
  const zoneLen = Math.max(calming.zone_length_m, 1);
  const positions = calming.bar_positions_m || [];

  const previewUrl = `${apiBase}/api/blueprint/${corridorId}/${trap.trap_id}?inline=1`;
  const downloadUrl = `${apiBase}/api/blueprint/${corridorId}/${trap.trap_id}`;

  return (
    <div className="rounded-lg border border-zinc-800 bg-zinc-900/50 p-3.5 space-y-3">
      <div className="flex items-center justify-between gap-2">
        <div>
          <div className="text-[10px] font-mono uppercase tracking-wider text-zinc-400">
            IRC:35-2015 Perceptual Countermeasure
          </div>
          <div className="font-serif-editorial text-sm font-bold text-white">
            Logarithmic Optical Speed-Bar Layout
          </div>
        </div>
        <span className="rounded border border-zinc-700 bg-zinc-950 px-2 py-0.5 font-mono text-[11px] text-zinc-200">
          {calming.num_bars} Bars · {calming.zone_length_m} m
        </span>
      </div>

      {/* Live To-Scale SVG Road Blueprint */}
      <div className="rounded border border-zinc-800 bg-zinc-950 p-2">
        <svg viewBox="0 0 360 72" className="w-full h-auto">
          {/* Approach direction label */}
          <line x1="12" y1="10" x2="72" y2="10" stroke="#a1a1aa" strokeWidth="1.2" />
          <polygon points="72,7 79,10 72,13" fill="#a1a1aa" />
          <text x="84" y="13" fill="#a1a1aa" fontSize="8" fontFamily="monospace">
            APPROACH ({trap.v85_approach_kmh} → {trap.v_safe_mid_kmh} km/h)
          </text>

          {/* Asphalt road strip */}
          <rect x="10" y="20" width="295" height="34" fill="#18181b" stroke="#3f3f46" strokeWidth="1" />
          <line x1="10" y1="23" x2="305" y2="23" stroke="#e4e4e7" strokeWidth="1" />
          <line x1="10" y1="51" x2="305" y2="51" stroke="#e4e4e7" strokeWidth="1" />
          <line x1="10" y1="37" x2="305" y2="37" stroke="#52525b" strokeWidth="0.9" strokeDasharray="6 5" />

          {/* Hazard entry box */}
          <rect x="305" y="20" width="45" height="34" fill="#27272a" stroke="#52525b" strokeWidth="1" />
          <text x="327.5" y="35" textAnchor="middle" fill="#f4f4f5" fontSize="7.5" fontWeight="bold" fontFamily="monospace">
            HAZARD
          </text>
          <text x="327.5" y="45" textAnchor="middle" fill="#a1a1aa" fontSize="7" fontFamily="monospace">
            ENTRY
          </text>

          {/* Exact logarithmic transverse speed bars */}
          {positions.map((pos, idx) => {
            const x = 16 + (pos / zoneLen) * 281;
            return (
              <rect
                key={idx}
                x={x}
                y="24.5"
                width="2.8"
                height="25"
                fill="#facc15"
              />
            );
          })}

          {/* Bottom ruler summary */}
          <text x="180" y="66" textAnchor="middle" fill="#a1a1aa" fontSize="8" fontFamily="monospace">
            Gap compression: {calming.first_gap_m} m → {calming.last_gap_m} m | Paint: {calming.paint_area_sqm} sq.m
          </text>
        </svg>
      </div>

      {/* Compact BOQ Strip */}
      <div className="grid grid-cols-3 gap-2 text-center font-mono">
        <div className="rounded border border-zinc-800 bg-zinc-950 p-2">
          <div className="text-[10px] text-zinc-500">SITE COST</div>
          <div className="text-xs font-bold text-white">
            ₹{calming.total_cost_inr.toLocaleString("en-IN")}
          </div>
        </div>
        <div className="rounded border border-zinc-800 bg-zinc-950 p-2">
          <div className="text-[10px] text-zinc-500">VS RADAR</div>
          <div className="text-xs font-bold text-emerald-400">
            -{calming.cost_savings_pct}%
          </div>
        </div>
        <div className="rounded border border-zinc-800 bg-zinc-950 p-2">
          <div className="text-[10px] text-zinc-500">EST. DROP</div>
          <div className="text-xs font-bold text-amber-400">
            -{calming.expected_speed_drop_kmh} km/h
          </div>
        </div>
      </div>

      {/* 1-Click PDF Actions */}
      <div className="grid grid-cols-2 gap-2 pt-1">
        <a
          href={downloadUrl}
          className="flex items-center justify-center gap-1.5 rounded bg-white px-3 py-2 text-xs font-semibold text-zinc-950 transition hover:bg-zinc-200"
        >
          <Download className="h-3.5 w-3.5" />
          Download PWD PDF
        </a>
        <a
          href={previewUrl}
          target="_blank"
          rel="noreferrer"
          className="flex items-center justify-center gap-1.5 rounded border border-zinc-700 bg-zinc-950 px-3 py-2 text-xs font-medium text-zinc-200 transition hover:border-zinc-500 hover:text-white"
        >
          <ExternalLink className="h-3.5 w-3.5" />
          Preview Blueprint
        </a>
      </div>
    </div>
  );
}