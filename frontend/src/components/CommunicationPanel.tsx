import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { CommSeriesPoint, CommStats } from "../types/telemetry";

interface CommunicationPanelProps {
  commStats: CommStats;
  commSeries: CommSeriesPoint[];
}

export function CommunicationPanel({ commStats, commSeries }: CommunicationPanelProps) {
  const counters = [
    { label: "Total Events", value: commStats.total_messages, tone: "text-sky-300" },
    { label: "Heartbeats", value: commStats.heartbeat_messages, tone: "text-emerald-300" },
    { label: "Allocation", value: commStats.task_allocation_messages, tone: "text-indigo-300" },
    { label: "Fault Alerts", value: commStats.fault_notifications, tone: "text-amber-300" },
    { label: "Reassignments", value: commStats.reassignment_messages, tone: "text-rose-300" },
  ];

  return (
    <section aria-label="Event-Triggered Communication" className="mnc-panel flex h-full flex-col">
      <div className="mnc-panel-header flex-wrap gap-2">
        <div>
          <h2 className="mnc-section-title">Event-Triggered Mesh Communication</h2>
          <p className="text-[11px] text-slate-500">
            Compared against simulated {commStats.periodic_baseline_rate_hz.toFixed(1)} Hz fixed-rate
            central polling ({commStats.periodic_baseline_messages.toLocaleString()} frames)
          </p>
        </div>

        <span className="rounded border border-emerald-500/35 bg-emerald-500/10 px-2 py-0.5 font-mono text-[10px] font-semibold text-emerald-300">
          -{commStats.bandwidth_saving_pct.toFixed(1)}% Overhead
        </span>
      </div>

      <div className="grid grid-cols-5 divide-x divide-slate-800/80 border-b border-slate-800/80">
        {counters.map((c) => (
          <div key={c.label} className="px-3 py-2.5">
            <div className="truncate text-[10px] uppercase tracking-wider text-slate-500">
              {c.label}
            </div>
            <div className={`mt-0.5 font-mono text-lg font-semibold tabular-nums ${c.tone}`}>
              {c.value}
            </div>
          </div>
        ))}
      </div>

      <div className="flex-1 p-4">
        <div className="mb-2 flex items-center justify-between text-[11px] text-slate-400">
          <span>Cumulative Packet Volume (Event-Triggered vs Periodic Baseline)</span>
          <span className="font-mono text-[10px] text-amber-300">SIMULATION DATA</span>
        </div>

        <div className="h-[220px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={commSeries} margin={{ top: 6, right: 10, left: -16, bottom: 0 }}>
              <defs>
                <linearGradient id="mncPeriodicGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#818cf8" stopOpacity={0.22} />
                  <stop offset="95%" stopColor="#818cf8" stopOpacity={0.01} />
                </linearGradient>
                <linearGradient id="mncEventGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#38bdf8" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#38bdf8" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.08)" />
              <XAxis dataKey="time_label" tick={{ fill: "#64748b", fontSize: 10 }} />
              <YAxis tick={{ fill: "#64748b", fontSize: 10 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0b1220",
                  borderColor: "rgba(148,163,184,0.22)",
                  borderRadius: "6px",
                  fontSize: "11px",
                }}
              />
              <Legend wrapperStyle={{ fontSize: "11px" }} />
              <Area
                type="monotone"
                dataKey="periodic_baseline_cumulative"
                name="Simulated Periodic Baseline"
                stroke="#818cf8"
                strokeWidth={1.8}
                strokeDasharray="4 4"
                fill="url(#mncPeriodicGrad)"
              />
              <Area
                type="monotone"
                dataKey="event_triggered_cumulative"
                name="EFADTO Event-Triggered"
                stroke="#38bdf8"
                strokeWidth={2}
                fill="url(#mncEventGrad)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </section>
  );
}
