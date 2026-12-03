import { ShieldAlert, Wrench } from "lucide-react";
import type { DroneTelemetry } from "../types/telemetry";
import {
  formatShortTimestamp,
  getAgentTone,
  getBatteryTone,
  getCommTone,
} from "../utils/statusStyles";

interface DroneAgentCardsProps {
  drones: DroneTelemetry[];
  layout?: "grid" | "stack";
  onSimulateFailure: (agentId: string) => void;
  onRestoreDrone: (agentId: string) => void;
}

export function DroneAgentCards({
  drones,
  layout = "grid",
  onSimulateFailure,
  onRestoreDrone,
}: DroneAgentCardsProps) {
  return (
    <section aria-label="Live Drone Monitoring" className="mnc-panel flex flex-col">
      <div className="mnc-panel-header">
        <div className="flex items-center gap-2">
          <span className="mnc-section-title">Fleet Agent Telemetry</span>
          <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
            3 NODES
          </span>
        </div>
        <div className="flex items-center gap-3 text-[10px] text-slate-400">
          <span className="inline-flex items-center gap-1">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" /> Healthy
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-1.5 w-1.5 rounded-full bg-amber-400" /> Suspect
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-1.5 w-1.5 rounded-full bg-rose-500" /> Failed
          </span>
        </div>
      </div>

      <div
        className={
          layout === "stack"
            ? "divide-y divide-slate-800/80"
            : "grid grid-cols-1 divide-y divide-slate-800/80 lg:grid-cols-3 lg:divide-x lg:divide-y-0"
        }
      >
        {drones.map((drone) => {
          const tone = getAgentTone(drone.status);
          const battTone = getBatteryTone(drone.battery_pct);
          const isFaulted =
            drone.link_dropped ||
            drone.status === "SUSPECTED_FAILURE" ||
            drone.status === "FAILED";

          const leftStripe =
            drone.status === "FAILED"
              ? "border-l-2 border-l-rose-500 bg-rose-950/10"
              : drone.status === "SUSPECTED_FAILURE"
              ? "border-l-2 border-l-amber-400 bg-amber-950/10"
              : "border-l-2 border-l-emerald-500/70";

          return (
            <article key={drone.agent_id} className={`px-4 py-3.5 transition ${leftStripe}`}>
              {/* Top Row: Callsign + Operational Status */}
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className={`h-2 w-2 rounded-full ${tone.dot}`} />
                    <h3 className="text-sm font-semibold tracking-tight text-white">
                      {drone.callsign}
                    </h3>
                    <span className="font-mono text-[10px] text-slate-400">
                      {drone.agent_id}
                    </span>
                  </div>
                  <p className="mt-0.5 truncate text-[11px] text-slate-400">
                    {drone.current_phase}
                  </p>
                </div>

                <span
                  className={`shrink-0 rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold ${tone.badge}`}
                >
                  {drone.status}
                </span>
              </div>

              {/* Dual Precision Meters */}
              <div className="mt-3 grid grid-cols-2 gap-4">
                <div>
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="text-slate-400">Battery</span>
                    <span className={`font-mono font-semibold tabular-nums ${battTone.text}`}>
                      {drone.battery_pct.toFixed(1)}%
                    </span>
                  </div>
                  <div className="mt-1 h-1 w-full overflow-hidden rounded-full bg-slate-800">
                    <div
                      className={`h-full rounded-full transition-all duration-300 ${battTone.bar}`}
                      style={{ width: `${Math.min(100, Math.max(0, drone.battery_pct))}%` }}
                    />
                  </div>
                </div>

                <div>
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="text-slate-400">Mission Progress</span>
                    <span className="font-mono font-semibold tabular-nums text-sky-300">
                      {drone.mission_progress_pct.toFixed(0)}%
                    </span>
                  </div>
                  <div className="mt-1 h-1 w-full overflow-hidden rounded-full bg-slate-800">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-sky-400 to-indigo-400 transition-all duration-300"
                      style={{
                        width: `${Math.min(100, Math.max(0, drone.mission_progress_pct))}%`,
                      }}
                    />
                  </div>
                </div>
              </div>

              {/* Clean Tabular Telemetry Grid */}
              <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1.5 border-t border-slate-800/70 pt-2.5 text-[11px]">
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-slate-500">Task</dt>
                  <dd className="font-mono font-medium text-sky-300">
                    {drone.current_task_id ?? "UNASSIGNED"}
                  </dd>
                </div>

                <div className="flex items-center justify-between gap-2">
                  <dt className="text-slate-500">Comm</dt>
                  <dd
                    className={`rounded border px-1.5 py-px font-mono text-[10px] font-medium ${getCommTone(
                      drone.comm_status
                    )}`}
                  >
                    {drone.comm_status}
                  </dd>
                </div>

                <div className="flex items-center justify-between gap-2">
                  <dt className="text-slate-500">Pos (XYZ)</dt>
                  <dd className="font-mono tabular-nums text-slate-300">
                    {drone.position.x.toFixed(0)}, {drone.position.y.toFixed(0)},{" "}
                    {drone.position.z.toFixed(0)}m
                  </dd>
                </div>

                <div className="flex items-center justify-between gap-2">
                  <dt className="text-slate-500">Heartbeat</dt>
                  <dd className="font-mono tabular-nums text-slate-300">
                    {formatShortTimestamp(drone.last_heartbeat_ts)}{" "}
                    <span className="text-slate-500">({drone.heartbeat_age_s.toFixed(1)}s)</span>
                  </dd>
                </div>
              </dl>

              {/* Micro Footer Action */}
              <div className="mt-2.5 flex items-center justify-between text-[10px]">
                <span className="font-mono text-slate-500">
                  Done <span className="text-slate-300">{drone.tasks_completed}</span> · Missed HB{" "}
                  <span className={drone.missed_heartbeats > 0 ? "text-amber-300" : "text-slate-300"}>
                    {drone.missed_heartbeats}
                  </span>
                </span>

                {isFaulted ? (
                  <button
                    type="button"
                    onClick={() => onRestoreDrone(drone.agent_id)}
                    className="inline-flex items-center gap-1 rounded border border-emerald-500/40 bg-emerald-500/10 px-2 py-0.5 font-medium text-emerald-300 transition hover:bg-emerald-500/20"
                  >
                    <Wrench className="h-3 w-3" />
                    Restore Link
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={() => onSimulateFailure(drone.agent_id)}
                    className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-800/50 px-2 py-0.5 font-medium text-slate-300 transition hover:border-rose-500/45 hover:bg-rose-500/15 hover:text-rose-200"
                  >
                    <ShieldAlert className="h-3 w-3" />
                    Inject Fault
                  </button>
                )}
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
