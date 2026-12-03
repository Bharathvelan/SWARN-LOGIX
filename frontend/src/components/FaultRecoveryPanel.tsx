import { CheckCircle2, Clock, ShieldAlert, Wrench } from "lucide-react";
import type { DroneTelemetry, FaultRecoverySnapshot } from "../types/telemetry";

interface FaultRecoveryPanelProps {
  faultRecovery: FaultRecoverySnapshot;
  drones: DroneTelemetry[];
  actionBusy: string | null;
  onSimulateFailure: (agentId?: string) => void;
  onRestoreDrone: (agentId?: string) => void;
}

export function FaultRecoveryPanel({
  faultRecovery,
  drones,
  actionBusy,
  onSimulateFailure,
  onRestoreDrone,
}: FaultRecoveryPanelProps) {
  const hasFaulted = drones.some(
    (d) => d.link_dropped || d.status === "SUSPECTED_FAILURE" || d.status === "FAILED"
  );
  const hasHealthy = drones.some(
    (d) => !d.link_dropped && d.status !== "SUSPECTED_FAILURE" && d.status !== "FAILED"
  );

  return (
    <section aria-label="Fault Detection and Recovery" className="mnc-panel flex h-full flex-col">
      <div className="mnc-panel-header">
        <div className="flex items-center gap-2">
          <h2 className="mnc-section-title">Fault Detection & Recovery</h2>
        </div>
        <span
          className={`rounded border px-2 py-0.5 font-mono text-[10px] font-semibold ${
            faultRecovery.active
              ? "border-amber-500/40 bg-amber-500/10 text-amber-300"
              : faultRecovery.stage === "TASK_REASSIGNED"
              ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
              : "border-slate-700 bg-[#060a13] text-slate-400"
          }`}
        >
          {faultRecovery.stage}
        </span>
      </div>

      <div className="flex flex-1 flex-col justify-between p-4">
        <div>
          <p className="text-[11px] leading-relaxed text-slate-400">
            Anti-false-positive watchdog: 1st missed heartbeat raises a link warning only.
            Reassignment triggers only after timeout confirmation and task lease invalidation.
          </p>

          <ol className="mt-3.5 divide-y divide-slate-800/70 rounded-md border border-slate-800/80 bg-[#070c16]">
            {faultRecovery.steps.map((step) => {
              const isDone = step.status === "done";
              const isActive = step.status === "active";
              return (
                <li key={step.key} className="flex items-start gap-2.5 px-3 py-2.5">
                  <div className="mt-0.5 shrink-0">
                    {isDone ? (
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                    ) : isActive ? (
                      <Clock className="h-3.5 w-3.5 animate-spin text-amber-400" />
                    ) : (
                      <span className="flex h-3.5 w-3.5 items-center justify-center rounded-full border border-slate-700 font-mono text-[9px] text-slate-500">
                        {step.step}
                      </span>
                    )}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <span
                        className={`text-xs font-medium ${
                          isDone
                            ? "text-slate-100"
                            : isActive
                            ? "text-amber-200"
                            : "text-slate-400"
                        }`}
                      >
                        {step.label}
                      </span>
                      <span className="font-mono text-[9px] uppercase text-slate-500">
                        {step.status}
                      </span>
                    </div>
                    <p className="mt-0.5 text-[11px] text-slate-500">{step.detail}</p>
                  </div>
                </li>
              );
            })}
          </ol>
        </div>

        <div className="mt-4 space-y-3 border-t border-slate-800/80 pt-3">
          <div className="grid grid-cols-3 divide-x divide-slate-800/80 rounded-md border border-slate-800/80 bg-[#070c16] text-center font-mono text-[11px]">
            <div className="py-2">
              <div className="text-[9px] uppercase text-slate-500">Target</div>
              <div className="mt-0.5 font-semibold text-rose-300">
                {faultRecovery.target_agent_id ?? "NONE"}
              </div>
            </div>
            <div className="py-2">
              <div className="text-[9px] uppercase text-slate-500">Replacement</div>
              <div className="mt-0.5 font-semibold text-emerald-300">
                {faultRecovery.replacement_agent_id ?? "—"}
              </div>
            </div>
            <div className="py-2">
              <div className="text-[9px] uppercase text-slate-500">Recovery</div>
              <div className="mt-0.5 font-semibold text-sky-300">
                {faultRecovery.recovery_duration_ms
                  ? `${faultRecovery.recovery_duration_ms.toFixed(0)} ms`
                  : "—"}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => onSimulateFailure()}
              disabled={actionBusy !== null || !hasHealthy}
              className="inline-flex h-8 flex-1 items-center justify-center gap-1.5 rounded-md border border-rose-500/50 bg-rose-600/20 px-3 text-xs font-semibold text-rose-200 transition hover:bg-rose-600/35 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ShieldAlert className="h-3.5 w-3.5 text-rose-400" />
              SIMULATE DRONE FAILURE
            </button>

            <button
              type="button"
              onClick={() => onRestoreDrone()}
              disabled={actionBusy !== null || !hasFaulted}
              className="inline-flex h-8 items-center justify-center gap-1.5 rounded-md border border-emerald-500/40 bg-emerald-500/15 px-3 text-xs font-medium text-emerald-200 transition hover:bg-emerald-500/25 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <Wrench className="h-3.5 w-3.5" />
              Restore
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
