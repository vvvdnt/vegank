import { useEffect, useRef } from "react";
import L from "leaflet";

function getSegmentColor(deltaV) {
  if (deltaV >= 25) return "#ef4444";
  if (deltaV >= 15) return "#f59e0b";
  return "#e4e4e7";
}

export default function CorridorMap({
  audit,
  selectedTrap,
  onSelectTrap,
  pickMode,
  customPoints,
  onMapPick,
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const corridorLayerRef = useRef(null);
  const markersLayerRef = useRef(null);
  const pickLayerRef = useRef(null);
  const lastCorridorKeyRef = useRef(null);
  const lastPannedTrapRef = useRef(null);
  const pickModeRef = useRef(pickMode);
  const onMapPickRef = useRef(onMapPick);

  pickModeRef.current = pickMode;
  onMapPickRef.current = onMapPick;

  // Initialize Leaflet map once with 100% free OpenStreetMap tiles
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: [18.5, 76.0],
      zoom: 6,
      zoomControl: true,
    });

    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);

    corridorLayerRef.current = L.layerGroup().addTo(map);
    markersLayerRef.current = L.layerGroup().addTo(map);
    pickLayerRef.current = L.layerGroup().addTo(map);

    map.on("click", (e) => {
      if (pickModeRef.current && onMapPickRef.current) {
        onMapPickRef.current(
          Number(e.latlng.lat.toFixed(5)),
          Number(e.latlng.lng.toFixed(5))
        );
      }
    });

    mapRef.current = map;
    setTimeout(() => map.invalidateSize(), 150);

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  // Draw corridor polyline, settlements, and fit bounds cleanly on corridor switch
  useEffect(() => {
    const map = mapRef.current;
    const layer = corridorLayerRef.current;
    if (!map || !layer) return;

    layer.clearLayers();
    if (!audit?.profile?.length) return;

    const profile = audit.profile;

    for (let i = 0; i < profile.length - 1; i++) {
      const p1 = profile[i];
      const p2 = profile[i + 1];
      const dv = Math.max(p1.delta_v85, p2.delta_v85);
      L.polyline(
        [
          [p1.lat, p1.lon],
          [p2.lat, p2.lon],
        ],
        {
          color: getSegmentColor(dv),
          weight: dv >= 15 ? 5 : 3.5,
          opacity: dv >= 15 ? 0.95 : 0.8,
        }
      ).addTo(layer);
    }

    (audit.settlements || []).forEach((st) => {
      L.circleMarker([st.lat, st.lon], {
        radius: 3.5,
        color: "#d4d4d8",
        weight: 1,
        fillColor: "#18181b",
        fillOpacity: 0.9,
      })
        .bindTooltip(`${st.name} (${st.kind}) · Km ${st.corridor_km}`, {
          direction: "top",
          offset: [0, -4],
        })
        .addTo(layer);
    });

    const corridorKey = `${audit.corridor.id}-${audit.fetched_at}`;
    if (lastCorridorKeyRef.current !== corridorKey) {
      lastCorridorKeyRef.current = corridorKey;
      lastPannedTrapRef.current = audit.traps?.[0]?.trap_id || null;
      const bounds = L.latLngBounds(profile.map((p) => [p.lat, p.lon]));
      map.invalidateSize();
      map.fitBounds(bounds, { padding: [36, 36], animate: false });
    }
  }, [audit]);

  // Draw interactive trap pins and pan only when user switches traps
  useEffect(() => {
    const map = mapRef.current;
    const layer = markersLayerRef.current;
    if (!map || !layer) return;

    layer.clearLayers();
    if (!audit?.traps?.length) return;

    audit.traps.forEach((trap) => {
      const isSelected = selectedTrap?.trap_id === trap.trap_id;
      const isCritical = trap.severity === "CRITICAL";
      const fill = isSelected ? "#ffffff" : isCritical ? "#ef4444" : "#f59e0b";
      const stroke = isSelected ? "#ef4444" : "#09090b";

      const marker = L.circleMarker([trap.lat, trap.lon], {
        radius: isSelected ? 10 : 7,
        color: stroke,
        weight: isSelected ? 3 : 2,
        fillColor: fill,
        fillOpacity: 1,
      }).addTo(layer);

      marker.bindTooltip(
        `<div style="font-size:11px;line-height:1.35">
          <strong>${trap.trap_id}</strong> · Km ${trap.km}<br/>
          ${trap.trap_type}<br/>
          ΔV85: <strong>+${trap.delta_v85_kmh} km/h</strong> (R=${trap.radius_m}m, G=${trap.grade_pct}%)
        </div>`,
        { direction: "top", offset: [0, -8] }
      );

      marker.on("click", () => {
        if (!pickModeRef.current) onSelectTrap(trap);
      });
    });

    if (selectedTrap && lastPannedTrapRef.current !== selectedTrap.trap_id) {
      lastPannedTrapRef.current = selectedTrap.trap_id;
      map.flyTo([selectedTrap.lat, selectedTrap.lon], Math.max(map.getZoom(), 13), {
        duration: 0.65,
      });
    }
  }, [audit, selectedTrap, onSelectTrap]);

  // Draw Start/End pins in Custom Map-Pick mode
  useEffect(() => {
    const layer = pickLayerRef.current;
    if (!layer) return;
    layer.clearLayers();

    if (customPoints?.start && !Number.isNaN(customPoints.start[0])) {
      L.circleMarker(customPoints.start, {
        radius: 7,
        color: "#ffffff",
        weight: 2,
        fillColor: "#10b981",
        fillOpacity: 1,
      })
        .bindTooltip("Custom Start Point", { permanent: true, direction: "right" })
        .addTo(layer);
    }
    if (customPoints?.end && !Number.isNaN(customPoints.end[0])) {
      L.circleMarker(customPoints.end, {
        radius: 7,
        color: "#ffffff",
        weight: 2,
        fillColor: "#ef4444",
        fillOpacity: 1,
      })
        .bindTooltip("Custom End Point", { permanent: true, direction: "right" })
        .addTo(layer);
    }
  }, [customPoints]);

  return (
    <div className="relative rounded-lg border border-zinc-800 overflow-hidden bg-zinc-950">
      <div
        ref={containerRef}
        className={`h-[420px] w-full ${pickMode ? "cursor-crosshair" : ""}`}
      />

      <div className="absolute bottom-3 left-3 z-[400] flex flex-wrap items-center gap-3 rounded border border-zinc-800 bg-zinc-950/90 px-3 py-1.5 text-[11px] text-zinc-300 backdrop-blur">
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-4 rounded-sm bg-zinc-200" /> Safe Geometry
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-4 rounded-sm bg-amber-500" /> ΔV85 ≥ 15 km/h
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-4 rounded-sm bg-red-500" /> Critical ≥ 25 km/h
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full border border-zinc-400 bg-zinc-900" /> Village / Hospital
        </span>
      </div>

      {pickMode && (
        <div className="absolute top-3 left-1/2 z-[400] -translate-x-1/2 rounded border border-zinc-200 bg-zinc-950/95 px-3.5 py-1.5 text-xs font-medium text-white shadow-lg">
          Map Pick Active: Click two points on any Indian highway to set Start &amp; End
        </div>
      )}
    </div>
  );
}