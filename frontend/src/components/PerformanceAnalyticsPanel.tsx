import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertCircle } from "lucide-react";
import type { AnalyticsSnapshot, CommSeriesPoint } from "../types/telemetry";

interface PerformanceAnalyticsPanelProps {
  analytics: AnalyticsSnapshot;
  commSeries: CommSeriesPoint[];
}

export function PerformanceAnalyticsPanel({
  analytics,
  commSeries,
}: PerformanceAnalyticsPanelProps) {
  const tooltipStyle = {
    backgroundColor: "#0b1220",
    borderColor: "rgba(148,163,184,0.22)",
    borderRadius: "6px",
    fontSize: "11px",
  };

  return (
    <section aria-label="Performance Analytics" className="mnc-panel overflow-hidden">
      <div className="mnc-panel-header flex-wrap gap-2">
        <h2 className="mnc-section-title">Performance Analytics</h2>

        <span className="inline-flex items-center gap-1.5 rounded border border-amber-500/35 bg-amber-500/10 px-2 py-0.5 font-mono text-[10px] font-medium text-amber-200">
          <AlertCircle className="h-3 w-3 text-amber-400" />
          {analytics.data_disclaimer}
        </span>
      </div>

      {/* Top KPI Summary Bar */}
      <div className="grid grid-cols-2 divide-x divide-y divide-slate-800/80 border-b border-slate-800/80 sm:grid-cols-4 sm:divide-y-0">
        <div className="px-4 py-3">
          <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            Task Completion Rate (Sim)
          </div>
          <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-emerald-300">
            {analytics.task_completion_rate_pct.toFixed(1)}%
          </div>
        </div>
        <div className="px-4 py-3">
          <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            Avg Fault Recovery (Sim)
          </div>
          <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-amber-300">
            {analytics.avg_fault_recovery_ms > 0
              ? `${analytics.avg_fault_recovery_ms.toFixed(0)} ms`
              : "Awaiting fault"}
          </div>
        </div>
        <div className="px-4 py-3">
          <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            Comm Overhead Saving (Sim)
          </div>
          <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-sky-300">
            {analytics.comm_overhead_reduction_pct.toFixed(1)}%
          </div>
        </div>
        <div className="px-4 py-3">
          <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            Avg Mission Duration (Sim)
          </div>
          <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-indigo-300">
            {analytics.avg_mission_execution_s > 0
              ? `${analytics.avg_mission_execution_s.toFixed(1)} s`
              : "Measuring..."}
          </div>
        </div>
      </div>

      {/* 6 Precision Recharts Grid */}
      <div className="grid grid-cols-1 divide-y divide-slate-800/80 md:grid-cols-2 md:divide-x xl:grid-cols-3">
        <div className="h-[245px] p-4">
          <div className="mb-2 flex items-center justify-between text-xs font-medium text-slate-200">
            <span>Task Completion Progress</span>
            <span className="font-mono text-[9px] text-amber-300">SIM DATA</span>
          </div>
          <ResponsiveContainer width="100%" height="84%">
            <LineChart data={analytics.completion_history}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.08)" />
              <XAxis dataKey="time_label" tick={{ fill: "#64748b", fontSize: 10 }} />
              <YAxis allowDecimals={false} tick={{ fill: "#64748b", fontSize: 10 }} />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend wrapperStyle={{ fontSize: 10 }} />
              <Line type="monotone" dataKey="completed" name="Completed" stroke="#10b981" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="in_progress" name="In Progress" stroke="#38bdf8" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="pending" name="Pending" stroke="#f59e0b" strokeWidth={1.6} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="h-[245px] p-4">
          <div className="mb-2 flex items-center justify-between text-xs font-medium text-slate-200">
            <span>Fault Recovery Latency (ms)</span>
            <span className="font-mono text-[9px] text-amber-300">SIM DATA</span>
          </div>
          {analytics.recovery_history.length === 0 ? (
            <div className="flex h-[84%] items-center justify-center text-center text-xs text-slate-500">
              Inject a drone failure to measure timeout detection &amp; EFADTO reassignment latency.
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="84%">
              <BarChart data={analytics.recovery_history}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.08)" />
                <XAxis dataKey="task_id" tick={{ fill: "#64748b", fontSize: 10 }} />
                <YAxis tick={{ fill: "#64748b", fontSize: 10 }} />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: 10 }} />
                <Bar dataKey="detection_ms" name="Timeout Detection" stackId="rec" fill="#f59e0b" />
                <Bar dataKey="reassignment_ms" name="EFADTO Reassign" stackId="rec" fill="#38bdf8" />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="h-[245px] p-4">
          <div className="mb-2 flex items-center justify-between text-xs font-medium text-slate-200">
            <span>Communication Overhead (msgs/s)</span>
            <span className="font-mono text-[9px] text-amber-300">SIM DATA</span>
          </div>
          <ResponsiveContainer width="100%" height="84%">
            <LineChart data={commSeries}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.08)" />
              <XAxis dataKey="time_label" tick={{ fill: "#64748b", fontSize: 10 }} />
              <YAxis tick={{ fill: "#64748b", fontSize: 10 }} />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend wrapperStyle={{ fontSize: 10 }} />
              <Line
                type="monotone"
                dataKey="periodic_rate_msg_s"
                name="Periodic Baseline"
                stroke="#818cf8"
                strokeDasharray="4 4"
                strokeWidth={1.8}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="event_rate_msg_s"
                name="Event-Triggered"
                stroke="#38bdf8"
                strokeWidth={2}
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="h-[245px] p-4">
          <div className="mb-2 flex items-center justify-between text-xs font-medium text-slate-200">
            <span>Agent Utilization (%)</span>
            <span className="font-mono text-[9px] text-amber-300">SIM DATA</span>
          </div>
          <ResponsiveContainer width="100%" height="84%">
            <BarChart data={analytics.agent_utilization}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.08)" />
              <XAxis dataKey="agent_id" tick={{ fill: "#64748b", fontSize: 10 }} />
              <YAxis domain={[0, 100]} tick={{ fill: "#64748b", fontSize: 10 }} />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend wrapperStyle={{ fontSize: 10 }} />
              <Bar dataKey="utilization_pct" name="Active Utilization %" fill="#10b981" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="h-[245px] p-4">
          <div className="mb-2 flex items-center justify-between text-xs font-medium text-slate-200">
            <span>Battery Consumption (%)</span>
            <span className="font-mono text-[9px] text-amber-300">SIM DATA</span>
          </div>
          <ResponsiveContainer width="100%" height="84%">
            <LineChart data={analytics.battery_history}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.08)" />
              <XAxis dataKey="time_label" tick={{ fill: "#64748b", fontSize: 10 }} />
              <YAxis domain={[0, 100]} tick={{ fill: "#64748b", fontSize: 10 }} />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend wrapperStyle={{ fontSize: 10 }} />
              <Line type="monotone" dataKey="drone_a" name="DRONE-A" stroke="#38bdf8" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="drone_b" name="DRONE-B" stroke="#818cf8" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="drone_c" name="DRONE-C" stroke="#10b981" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="h-[245px] p-4">
          <div className="mb-2 flex items-center justify-between text-xs font-medium text-slate-200">
            <span>Mission Execution Time (s)</span>
            <span className="font-mono text-[9px] text-amber-300">SIM DATA</span>
          </div>
          {analytics.task_execution_history.length === 0 ? (
            <div className="flex h-[84%] items-center justify-center text-center text-xs text-slate-500">
              Awaiting first simulated mission completion...
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="84%">
              <BarChart data={analytics.task_execution_history}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.08)" />
                <XAxis dataKey="task_id" tick={{ fill: "#64748b", fontSize: 10 }} />
                <YAxis tick={{ fill: "#64748b", fontSize: 10 }} />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: 10 }} />
                <Bar dataKey="duration_s" name="Duration (s)" fill="#818cf8" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>
    </section>
  );
}
