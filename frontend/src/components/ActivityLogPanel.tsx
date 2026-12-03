import { useMemo, useState } from "react";
import type { ActivityLogEntry } from "../types/telemetry";
import { formatShortTimestamp, formatSimTime } from "../utils/statusStyles";

interface ActivityLogPanelProps {
  entries: ActivityLogEntry[];
  maxHeightClass?: string;
}

const CATEGORIES: Array<"ALL" | ActivityLogEntry["category"]> = [
  "ALL",
  "FAULTS",
  "EFADTO",
  "MISSIONS",
  "SYSTEM",
];

export function ActivityLogPanel({
  entries,
  maxHeightClass = "max-h-[360px]",
}: ActivityLogPanelProps) {
  const [filter, setFilter] = useState<"ALL" | ActivityLogEntry["category"]>("ALL");

  const filtered = useMemo(() => {
    if (filter === "ALL") return entries;
    return entries.filter((e) => e.category === filter);
  }, [entries, filter]);

  const severityTone = (sev: ActivityLogEntry["severity"]) => {
    switch (sev) {
      case "success":
        return "border-emerald-500/35 bg-emerald-500/10 text-emerald-300";
      case "warning":
        return "border-amber-500/40 bg-amber-500/10 text-amber-300";
      case "error":
        return "border-rose-500/45 bg-rose-500/15 text-rose-300";
      default:
        return "border-sky-500/30 bg-sky-500/10 text-sky-300";
    }
  };

  return (
    <section aria-label="Activity Log" className="mnc-panel flex h-full flex-col overflow-hidden">
      <div className="mnc-panel-header flex-wrap gap-2">
        <div className="flex items-center gap-2">
          <h2 className="mnc-section-title">Decentralized Event Stream</h2>
          <span className="font-mono text-[10px] text-slate-500">{filtered.length} events</span>
        </div>

        <div className="inline-flex items-center overflow-hidden rounded-md border border-slate-800 bg-[#060a13]">
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setFilter(cat)}
              className={`px-2.5 py-1 font-mono text-[10px] font-medium transition ${
                filter === cat
                  ? "bg-sky-500/20 text-sky-300"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      <div className={`${maxHeightClass} flex-1 divide-y divide-slate-800/60 overflow-y-auto`}>
        {filtered.length === 0 ? (
          <div className="py-10 text-center text-xs text-slate-500">
            No events recorded for filter &ldquo;{filter}&rdquo;.
          </div>
        ) : (
          filtered.map((entry) => (
            <div
              key={entry.id}
              className="flex items-start justify-between gap-3 px-4 py-2.5 text-xs transition hover:bg-slate-900/40"
            >
              <div className="flex min-w-0 flex-1 items-start gap-2.5">
                <span
                  className={`mt-0.5 shrink-0 rounded border px-1.5 py-px font-mono text-[9.5px] font-semibold ${severityTone(
                    entry.severity
                  )}`}
                >
                  {entry.event_type}
                </span>
                <div className="min-w-0 flex-1">
                  <p className="leading-snug text-slate-200">{entry.message}</p>
                  <div className="mt-0.5 flex flex-wrap items-center gap-2 font-mono text-[10px] text-slate-500">
                    <span>{entry.category}</span>
                    {entry.agent_id && <span className="text-sky-400">{entry.agent_id}</span>}
                    {entry.task_id && <span className="text-indigo-400">{entry.task_id}</span>}
                  </div>
                </div>
              </div>

              <div className="shrink-0 text-right font-mono text-[10px] tabular-nums text-slate-500">
                <div className="text-slate-300">{formatShortTimestamp(entry.timestamp)}</div>
                <div>T+{formatSimTime(entry.sim_time_s)}</div>
              </div>
            </div>
          ))
        )}
      </div>
    </section>
  );
}
