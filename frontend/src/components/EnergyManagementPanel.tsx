import { AlertTriangle } from "lucide-react";
import type { DroneTelemetry } from "../types/telemetry";
import { getBatteryTone } from "../utils/statusStyles";

interface EnergyManagementPanelProps {
  drones: DroneTelemetry[];
}

export function EnergyManagementPanel({ drones }: EnergyManagementPanelProps) {
  return (
    <section aria-label="Energy Management" className="mnc-panel flex h-full flex-col">
      <div className="mnc-panel-header">
        <h2 className="mnc-section-title">Power & Battery-Aware Eligibility</h2>
        <span className="font-mono text-[10px] text-slate-500">
          Warn &lt; 30% · Reserve 15%
        </span>
      </div>

      <div className="flex-1 divide-y divide-slate-800/80">
        {drones.map((drone) => {
          const battTone = getBatteryTone(drone.battery_pct);
          const isEligible = drone.battery_eligibility.startsWith("ELIGIBLE");
          const isLimited = drone.battery_eligibility.startsWith("LIMITED");

          return (
            <div key={drone.agent_id} className="px-4 py-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-semibold text-white">
                    {drone.agent_id}
                  </span>
                  {drone.low_battery_warning && (
                    <span className="inline-flex items-center gap-1 rounded border border-amber-500/40 bg-amber-500/10 px-1.5 py-0.5 font-mono text-[9px] font-semibold text-amber-300">
                      <AlertTriangle className="h-2.5 w-2.5" />
                      LOW BATT
                    </span>
                  )}
                </div>

                <span
                  className={`rounded border px-1.5 py-0.5 font-mono text-[10px] font-medium ${
                    isEligible
                      ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                      : isLimited
                      ? "border-amber-500/40 bg-amber-500/10 text-amber-300"
                      : "border-rose-500/40 bg-rose-500/10 text-rose-300"
                  }`}
                >
                  {drone.battery_eligibility}
                </span>
              </div>

              <div className="mt-2 flex items-center gap-3">
                <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-800">
                  <div
                    className={`h-full rounded-full transition-all duration-300 ${battTone.bar}`}
                    style={{ width: `${Math.min(100, Math.max(0, drone.battery_pct))}%` }}
                  />
                </div>
                <span className={`font-mono text-xs font-semibold tabular-nums ${battTone.text}`}>
                  {drone.battery_pct.toFixed(1)}%
                </span>
              </div>

              <div className="mt-2 grid grid-cols-3 gap-2 font-mono text-[11px]">
                <div>
                  <span className="text-[10px] text-slate-500">Consumed </span>
                  <span className="text-slate-300">{drone.energy_consumed_wh.toFixed(1)} Wh</span>
                </div>
                <div>
                  <span className="text-[10px] text-slate-500">Range </span>
                  <span className="text-sky-300">
                    {drone.estimated_remaining_range_m.toFixed(0)} m
                  </span>
                </div>
                <div className="text-right">
                  <span className="text-[10px] text-slate-500">Cap </span>
                  <span className="text-indigo-300">~{drone.estimated_remaining_tasks} tasks</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
