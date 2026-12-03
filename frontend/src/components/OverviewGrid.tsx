import type { OverviewMetrics } from "../types/telemetry";

interface OverviewGridProps {
  overview: OverviewMetrics;
}

export function OverviewGrid({ overview }: OverviewGridProps) {
  const networkHealthy = overview.network_status.includes("NOMINAL");

  const metrics = [
    {
      label: "Total Drone Agents",
      value: String(overview.total_agents),
      detail: "EFADTO Peer Fleet",
      dot: "bg-sky-400",
    },
    {
      label: "Active Agents",
      value: String(overview.active_agents),
      detail: `${overview.suspected_agents} suspected`,
      dot: "bg-emerald-400",
    },
    {
      label: "Failed Agents",
      value: String(overview.failed_agents),
      detail:
        overview.failed_agents > 0
          ? "Confirmed offline"
          : overview.suspected_agents > 0
          ? `${overview.suspected_agents} suspected`
          : "Zero faults",
      dot:
        overview.failed_agents > 0
          ? "bg-rose-500"
          : overview.suspected_agents > 0
          ? "bg-amber-400"
          : "bg-slate-600",
    },
    {
      label: "Available Tasks",
      value: String(overview.available_tasks),
      detail: "Open auction queue",
      dot: "bg-violet-400",
    },
    {
      label: "Completed Tasks",
      value: String(overview.completed_tasks),
      detail: `${overview.in_progress_tasks} executing`,
      dot: "bg-emerald-400",
    },
    {
      label: "Pending Tasks",
      value: String(overview.pending_tasks),
      detail: "Queued / reassigning",
      dot: overview.pending_tasks > 0 ? "bg-amber-400" : "bg-slate-600",
    },
    {
      label: "Network Connectivity",
      value: overview.network_status,
      detail: "Event-triggered mesh",
      dot: networkHealthy ? "bg-emerald-400" : "bg-amber-400",
      compact: true,
    },
    {
      label: "Mission Status",
      value: overview.mission_status.replace("_", " "),
      detail: overview.sim_paused ? "Paused by operator" : "Autonomous execution",
      dot:
        overview.mission_status === "ACTIVE"
          ? "bg-emerald-400"
          : overview.mission_status === "DEGRADED_RECOVERY"
          ? "bg-amber-400"
          : "bg-sky-400",
      compact: true,
    },
  ];

  return (
    <section aria-label="Main Swarm Overview" className="mnc-panel overflow-hidden">
      <div className="grid grid-cols-2 divide-x divide-y divide-slate-800/80 sm:grid-cols-4 xl:grid-cols-8 xl:divide-y-0">
        {metrics.map((m) => (
          <div key={m.label} className="px-4 py-3 transition hover:bg-slate-900/50">
            <div className="flex items-center justify-between gap-2">
              <span className="truncate text-[10px] font-semibold uppercase tracking-[0.11em] text-slate-400">
                {m.label}
              </span>
              <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${m.dot}`} />
            </div>
            <div
              className={`mt-1.5 font-mono font-semibold tabular-nums text-white ${
                m.compact ? "truncate text-xs leading-6" : "text-xl leading-6"
              }`}
              title={m.value}
            >
              {m.value}
            </div>
            <div className="mt-0.5 truncate text-[11px] text-slate-500">{m.detail}</div>
          </div>
        ))}
      </div>
    </section>
  );
}
