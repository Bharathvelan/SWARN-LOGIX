import { useEffect, useMemo } from "react";
import L from "leaflet";
import {
  Circle,
  MapContainer,
  Marker,
  Polyline,
  Popup,
  SVGOverlay,
  Tooltip,
  useMap,
} from "react-leaflet";
import { AlertTriangle, Compass } from "lucide-react";
import type { DroneTelemetry, TaskRecord, Waypoint } from "../types/telemetry";
import { getAgentTone } from "../utils/statusStyles";

interface MissionMapProps {
  drones: DroneTelemetry[];
  waypoints: Waypoint[];
  tasks: TaskRecord[];
}

function MapFitController() {
  const map = useMap();
  useEffect(() => {
    map.fitBounds(
      [
        [45, 45],
        [655, 955],
      ],
      { padding: [22, 22] }
    );
  }, [map]);
  return null;
}

function createDroneDivIcon(drone: DroneTelemetry): L.DivIcon {
  const tone = getAgentTone(drone.status);
  const isFaulted =
    drone.status === "FAILED" || drone.status === "SUSPECTED_FAILURE" || drone.link_dropped;
  const ringColor =
    drone.status === "FAILED"
      ? "#ef4444"
      : drone.status === "SUSPECTED_FAILURE" || drone.link_dropped
      ? "#f59e0b"
      : "#38bdf8";

  const html = `
    <div style="position:relative;width:44px;height:44px;display:flex;align-items:center;justify-content:center;">
      <svg width="44" height="44" viewBox="0 0 44 44" style="overflow:visible;">
        <circle cx="22" cy="22" r="15" fill="none" stroke="${ringColor}" stroke-width="1.25" opacity="0.5" class="drone-ping-ring" />
        <g transform="rotate(${drone.heading_deg} 22 22)">
          ${
            isFaulted
              ? `<circle cx="22" cy="22" r="11" fill="${tone.hex}" fill-opacity="0.22" stroke="${tone.hex}" stroke-width="2" />
                 <path d="M17 17 L27 27 M27 17 L17 27" stroke="#fecdd3" stroke-width="2.2" stroke-linecap="round" />`
              : `<polygon points="22,8 30,28 22,23.5 14,28" fill="${tone.hex}" stroke="#f8fafc" stroke-width="1.3" />`
          }
        </g>
      </svg>
      <div style="position:absolute;bottom:-15px;left:50%;transform:translateX(-50%);background:rgba(6,10,19,0.94);border:1px solid ${tone.hex}88;color:#f1f5f9;padding:1px 5px;border-radius:4px;font-family:'JetBrains Mono',monospace;font-size:9.5px;font-weight:600;white-space:nowrap;letter-spacing:0.03em;">
        ${drone.agent_id} · ${drone.position.z.toFixed(0)}m
      </div>
    </div>
  `;

  return L.divIcon({
    html,
    className: "swarm-drone-marker",
    iconSize: [44, 44],
    iconAnchor: [22, 22],
  });
}

function createWaypointIcon(
  wp: Waypoint,
  hasCompletedHere: boolean,
  hasPendingHere: boolean
): L.DivIcon {
  const isDepot = wp.kind === "depot";
  const color = isDepot
    ? "#38bdf8"
    : hasCompletedHere && !hasPendingHere
    ? "#10b981"
    : hasPendingHere
    ? "#818cf8"
    : "#64748b";

  const symbol = isDepot ? "H" : hasCompletedHere && !hasPendingHere ? "✓" : "◆";

  const html = `
    <div style="position:relative;display:flex;flex-direction:column;align-items:center;">
      <div style="width:20px;height:20px;border-radius:${
        isDepot ? "4px" : "9999px"
      };background:rgba(8,13,25,0.95);border:1.5px solid ${color};color:${color};display:flex;align-items:center;justify-content:center;font-family:'JetBrains Mono',monospace;font-size:10px;font-weight:700;box-shadow:0 0 10px ${color}33;">
        ${symbol}
      </div>
      <span style="margin-top:2px;background:rgba(6,10,19,0.9);border:1px solid rgba(51,65,85,0.7);color:#cbd5e1;padding:0 4px;border-radius:3px;font-family:'JetBrains Mono',monospace;font-size:9px;white-space:nowrap;">
        ${wp.id}
      </span>
    </div>
  `;

  return L.divIcon({
    html,
    className: "swarm-waypoint-marker",
    iconSize: [52, 34],
    iconAnchor: [26, 10],
  });
}

export function MissionMap({ drones, waypoints, tasks }: MissionMapProps) {
  const completedZoneIds = useMemo(() => {
    const set = new Set<string>();
    for (const t of tasks) {
      if (t.status === "COMPLETED") {
        set.add(t.dropoff_zone.split(" ")[0]);
      }
    }
    return set;
  }, [tasks]);

  const activeZoneIds = useMemo(() => {
    const set = new Set<string>();
    for (const t of tasks) {
      if (t.status !== "COMPLETED") {
        set.add(t.dropoff_zone.split(" ")[0]);
      }
    }
    return set;
  }, [tasks]);

  const tasksById = useMemo(() => {
    const map = new Map<string, TaskRecord>();
    for (const t of tasks) map.set(t.task_id, t);
    return map;
  }, [tasks]);

  const failedDrones = drones.filter(
    (d) => d.status === "FAILED" || d.status === "SUSPECTED_FAILURE"
  );

  return (
    <section aria-label="Simulated 2D Mission Map" className="mnc-panel flex h-full flex-col overflow-hidden">
      <div className="mnc-panel-header flex-wrap gap-2">
        <div className="flex items-center gap-2">
          <Compass className="h-3.5 w-3.5 text-sky-400" />
          <h2 className="mnc-section-title">Tactical Airspace Display</h2>
          <span className="font-mono text-[10px] text-slate-500">1000m × 700m</span>
        </div>

        <span className="inline-flex items-center gap-1.5 rounded border border-amber-500/35 bg-amber-500/10 px-2 py-0.5 font-mono text-[10px] font-medium text-amber-200">
          <AlertTriangle className="h-3 w-3 text-amber-400" />
          Simulated Environment — Not Live GPS / PX4 Telemetry
        </span>
      </div>

      {/* Interactive React-Leaflet Canvas with Tactical Radar Grid & Floating Avionics Legend */}
      <div className="relative min-h-[440px] flex-1 bg-[#060a13]">
        <MapContainer
          crs={L.CRS.Simple}
          bounds={[
            [0, 0],
            [700, 1000],
          ]}
          center={[360, 500]}
          zoom={0}
          minZoom={-1}
          maxZoom={2}
          scrollWheelZoom={true}
          attributionControl={false}
          className="h-full min-h-[440px] w-full"
        >
          <MapFitController />

          <SVGOverlay
            bounds={[
              [0, 0],
              [700, 1000],
            ]}
          >
            <svg viewBox="0 0 1000 700" className="h-full w-full">
              <defs>
                <pattern id="tacticalMinor" width="50" height="50" patternUnits="userSpaceOnUse">
                  <path
                    d="M 50 0 L 0 0 0 50"
                    fill="none"
                    stroke="rgba(148, 163, 184, 0.055)"
                    strokeWidth="1"
                  />
                </pattern>
                <pattern id="tacticalMajor" width="200" height="200" patternUnits="userSpaceOnUse">
                  <rect width="200" height="200" fill="url(#tacticalMinor)" />
                  <path
                    d="M 200 0 L 0 0 0 200"
                    fill="none"
                    stroke="rgba(56, 189, 248, 0.11)"
                    strokeWidth="1"
                  />
                </pattern>
              </defs>
              <rect width="1000" height="700" fill="url(#tacticalMajor)" />

              {/* Concentric Range Rings */}
              <circle
                cx="500"
                cy="350"
                r="140"
                fill="none"
                stroke="rgba(56, 189, 248, 0.1)"
                strokeDasharray="3 5"
              />
              <circle
                cx="500"
                cy="350"
                r="280"
                fill="none"
                stroke="rgba(56, 189, 248, 0.08)"
                strokeDasharray="3 5"
              />
              <circle
                cx="500"
                cy="350"
                r="420"
                fill="none"
                stroke="rgba(129, 140, 248, 0.09)"
                strokeDasharray="6 6"
              />

              {/* Operational Boundary */}
              <rect
                x="45"
                y="45"
                width="910"
                height="610"
                rx="8"
                fill="none"
                stroke="rgba(148, 163, 184, 0.22)"
                strokeWidth="1"
                strokeDasharray="8 6"
              />
              <text
                x="60"
                y="68"
                fill="rgba(148, 163, 184, 0.5)"
                fontSize="11"
                fontFamily="JetBrains Mono, monospace"
              >
                SECTOR CORRIDOR · CRS.SIMPLE SYNTHETIC XYZ
              </text>
            </svg>
          </SVGOverlay>

          {waypoints.map((wp) => {
            const completedHere = completedZoneIds.has(wp.id);
            const pendingHere = activeZoneIds.has(wp.id);
            return (
              <Marker
                key={wp.id}
                position={[wp.position.y, wp.position.x]}
                icon={createWaypointIcon(wp, completedHere, pendingHere)}
              >
                <Tooltip direction="top" offset={[0, -10]}>
                  <div className="font-mono text-[11px]">
                    <div className="font-semibold text-sky-300">
                      {wp.id} · {wp.name}
                    </div>
                    <div className="text-slate-300">
                      {wp.kind.toUpperCase()} ({wp.position.x}m, {wp.position.y}m, {wp.position.z}m)
                    </div>
                  </div>
                </Tooltip>
              </Marker>
            );
          })}

          {drones.map((drone) => {
            const tone = getAgentTone(drone.status);
            const activeTask = drone.current_task_id
              ? tasksById.get(drone.current_task_id)
              : undefined;

            const trailPositions: [number, number][] = drone.trail.map((pt) => [pt.y, pt.x]);
            const routePositions: [number, number][] = activeTask
              ? [
                  [drone.position.y, drone.position.x],
                  ...(drone.mission_progress_pct < 42
                    ? [
                        [activeTask.pickup_position.y, activeTask.pickup_position.x] as [
                          number,
                          number,
                        ],
                      ]
                    : []),
                  [activeTask.dropoff_position.y, activeTask.dropoff_position.x],
                ]
              : drone.target_position
              ? [
                  [drone.position.y, drone.position.x],
                  [drone.target_position.y, drone.target_position.x],
                ]
              : [];

            return (
              <div key={`routes-${drone.agent_id}`}>
                {trailPositions.length > 1 && (
                  <Polyline
                    positions={trailPositions}
                    pathOptions={{
                      color: tone.hex,
                      weight: 1.5,
                      opacity: 0.35,
                    }}
                  />
                )}
                {routePositions.length > 1 && (
                  <Polyline
                    positions={routePositions}
                    pathOptions={{
                      color: activeTask ? "#818cf8" : "#38bdf8",
                      weight: 2.2,
                      opacity: 0.9,
                      dashArray: "7 7",
                      className: "animated-route-line",
                    }}
                  />
                )}
              </div>
            );
          })}

          {failedDrones.map((drone) => (
            <Circle
              key={`fault-ring-${drone.agent_id}`}
              center={[drone.position.y, drone.position.x]}
              radius={36}
              pathOptions={{
                color: drone.status === "FAILED" ? "#ef4444" : "#f59e0b",
                fillColor: drone.status === "FAILED" ? "#ef4444" : "#f59e0b",
                fillOpacity: 0.14,
                weight: 1.5,
                dashArray: "4 4",
              }}
            />
          ))}

          {drones.map((drone) => (
            <Marker
              key={drone.agent_id}
              position={[drone.position.y, drone.position.x]}
              icon={createDroneDivIcon(drone)}
            >
              <Popup>
                <div className="min-w-[180px] space-y-1 font-mono text-xs">
                  <div className="flex items-center justify-between border-b border-slate-800 pb-1">
                    <strong className="text-sky-300">{drone.agent_id}</strong>
                    <span>{drone.status}</span>
                  </div>
                  <div>Battery: {drone.battery_pct.toFixed(1)}%</div>
                  <div>Task: {drone.current_task_id ?? "None"}</div>
                  <div>
                    Pos: ({drone.position.x.toFixed(0)}, {drone.position.y.toFixed(0)},{" "}
                    {drone.position.z.toFixed(0)}) m
                  </div>
                  <div>Speed: {drone.speed_mps.toFixed(1)} m/s</div>
                </div>
              </Popup>
            </Marker>
          ))}
        </MapContainer>

        {/* Bottom Floating Avionics Legend */}
        <div className="pointer-events-none absolute bottom-3 left-3 z-[400] flex flex-wrap items-center gap-3 rounded-md border border-slate-700/70 bg-[#080d19]/90 px-3 py-1.5 text-[10px] text-slate-300 backdrop-blur-md">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-sm border border-sky-400" />
            Depot (H)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full border border-indigo-400" />
            Delivery Point
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full border border-emerald-400" />
            Completed (✓)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-0.5 w-3.5 border-t-2 border-dashed border-indigo-400" />
            Route Vector
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full border border-rose-500 bg-rose-500/25" />
            Fault Zone
          </span>
        </div>
      </div>
    </section>
  );
}
