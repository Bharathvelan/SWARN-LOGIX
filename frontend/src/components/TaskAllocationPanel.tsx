import { Award, Gavel, Timer } from "lucide-react";
import type { TaskBid, TaskRecord } from "../types/telemetry";
import {
  getOwnershipBadge,
  getPriorityBadge,
  getTaskStatusBadge,
} from "../utils/statusStyles";

interface TaskAllocationPanelProps {
  tasks: TaskRecord[];
  recentBids: TaskBid[];
}

export function TaskAllocationPanel({ tasks, recentBids }: TaskAllocationPanelProps) {
  return (
    <section aria-label="Decentralized Task Allocation EFADTO" className="mnc-panel overflow-hidden">
      <div className="mnc-panel-header flex-wrap gap-2">
        <div className="flex items-center gap-2.5">
          <h2 className="mnc-section-title">EFADTO Distributed Task Ledger</h2>
          <span className="font-mono text-[10px] text-slate-500">
            Autonomous Bidding · Versioned Records · Lease TTL 4.5s
          </span>
        </div>

        <span className="rounded border border-slate-700/80 bg-[#060a13] px-2 py-0.5 font-mono text-[10px] text-sky-300">
          NO CENTRAL ASSIGNER
        </span>
      </div>

      <div className="grid grid-cols-1 divide-y divide-slate-800/80 xl:grid-cols-12 xl:divide-x xl:divide-y-0">
        {/* Task Ownership Ledger Table */}
        <div className="overflow-x-auto xl:col-span-8">
          <table className="w-full min-w-[740px] text-left text-xs">
            <thead className="border-b border-slate-800/80 bg-[#080d19] text-[10px] font-semibold uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-4 py-2.5">Task</th>
                <th className="px-3 py-2.5">Priority</th>
                <th className="px-3 py-2.5">Assigned</th>
                <th className="px-3 py-2.5">Distance</th>
                <th className="px-3 py-2.5">Est. Energy</th>
                <th className="px-3 py-2.5">Ownership</th>
                <th className="px-3 py-2.5">Lease / Ver</th>
                <th className="px-4 py-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {tasks.map((task) => {
                const leaseRatio =
                  task.lease_ttl_s > 0
                    ? Math.min(100, Math.max(0, (task.lease_remaining_s / task.lease_ttl_s) * 100))
                    : 0;
                return (
                  <tr key={task.task_id} className="transition hover:bg-slate-900/45">
                    <td className="px-4 py-2.5">
                      <div className="font-mono font-semibold text-sky-300">{task.task_id}</div>
                      <div className="text-[11px] text-slate-400">{task.title}</div>
                    </td>
                    <td className="px-3 py-2.5">
                      <span
                        className={`inline-block rounded border px-1.5 py-0.5 font-mono text-[10px] font-medium ${getPriorityBadge(
                          task.priority
                        )}`}
                      >
                        {task.priority}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 font-mono font-medium text-slate-200">
                      {task.assigned_drone ?? <span className="text-slate-500">—</span>}
                      {task.reassignment_count > 0 && (
                        <span className="ml-1.5 rounded bg-indigo-500/20 px-1 py-px text-[9px] text-indigo-300">
                          ×{task.reassignment_count}
                        </span>
                      )}
                    </td>
                    <td className="px-3 py-2.5 font-mono tabular-nums text-slate-300">
                      {task.distance_m.toFixed(0)}m
                    </td>
                    <td className="px-3 py-2.5 font-mono tabular-nums text-slate-300">
                      {task.estimated_energy_pct.toFixed(1)}%{" "}
                      <span className="text-slate-500">({task.estimated_energy_wh.toFixed(0)}Wh)</span>
                    </td>
                    <td className="px-3 py-2.5">
                      <span
                        className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 font-mono text-[10px] ${getOwnershipBadge(
                          task.ownership_status
                        )}`}
                      >
                        <Award className="h-2.5 w-2.5" />
                        {task.owner_id ? `${task.owner_id} · ` : ""}
                        {task.ownership_status}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 font-mono">
                      <div className="flex items-center justify-between gap-2 text-[10px]">
                        <span className="font-semibold text-indigo-300">v{task.version}</span>
                        <span className="inline-flex items-center gap-1 tabular-nums text-slate-400">
                          <Timer className="h-2.5 w-2.5 text-sky-400" />
                          {task.status === "COMPLETED"
                            ? "Released"
                            : task.lease_remaining_s > 0
                            ? `${task.lease_remaining_s.toFixed(1)}s`
                            : "Expired"}
                        </span>
                      </div>
                      <div className="mt-1 h-1 w-20 overflow-hidden rounded-full bg-slate-800">
                        <div
                          className={`h-full transition-all duration-200 ${
                            leaseRatio < 30 ? "bg-amber-400" : "bg-sky-400"
                          }`}
                          style={{ width: `${task.status === "COMPLETED" ? 0 : leaseRatio}%` }}
                        />
                      </div>
                    </td>
                    <td className="px-4 py-2.5">
                      <div className="flex flex-col gap-0.5">
                        <span
                          className={`inline-block w-fit rounded border px-1.5 py-0.5 font-mono text-[10px] font-medium ${getTaskStatusBadge(
                            task.status
                          )}`}
                        >
                          {task.status}
                        </span>
                        <span className="font-mono text-[10px] tabular-nums text-slate-500">
                          {task.progress_pct.toFixed(0)}%
                        </span>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Distributed Peer Bidding Feed */}
        <div className="flex flex-col bg-[#080d19]/60 xl:col-span-4">
          <div className="flex items-center justify-between border-b border-slate-800/80 px-4 py-2.5">
            <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.12em] text-slate-300">
              <Gavel className="h-3.5 w-3.5 text-indigo-400" />
              Distributed Peer Bids
            </span>
            <span className="font-mono text-[10px] text-slate-500">Agent-Local Utility</span>
          </div>

          <div className="max-h-[305px] divide-y divide-slate-800/60 overflow-y-auto">
            {recentBids.length === 0 ? (
              <div className="py-10 text-center text-xs text-slate-500">
                No distributed bids recorded yet.
              </div>
            ) : (
              recentBids.slice(0, 12).map((bid) => (
                <div key={bid.bid_id} className="px-4 py-2.5 text-[11px] transition hover:bg-slate-900/40">
                  <div className="flex items-center justify-between font-mono">
                    <span className="font-semibold text-slate-200">
                      {bid.agent_id} <span className="text-slate-500">→</span>{" "}
                      <span className="text-sky-300">{bid.task_id}</span>
                    </span>
                    <span
                      className={`font-semibold tabular-nums ${
                        bid.eligible ? "text-emerald-400" : "text-rose-400"
                      }`}
                    >
                      {bid.eligible ? `${bid.score.toFixed(1)} pts` : "INELIGIBLE"}
                    </span>
                  </div>
                  {bid.eligible && (
                    <div className="mt-1.5 h-1 w-full overflow-hidden rounded-full bg-slate-800">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-sky-500 to-indigo-400"
                        style={{ width: `${Math.min(100, (bid.score / 115) * 100)}%` }}
                      />
                    </div>
                  )}
                  <div className="mt-1 flex items-center justify-between font-mono text-[10px] text-slate-500">
                    <span>
                      Batt {bid.battery_pct.toFixed(0)}% · Dist {bid.distance_m.toFixed(0)}m · Load{" "}
                      {bid.workload}
                    </span>
                    <span>R#{bid.round_id}</span>
                  </div>
                  <div className="mt-0.5 truncate text-[10px] text-slate-500">
                    {bid.eligibility_reason}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
