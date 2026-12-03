import { useState } from "react";
import {
  AlertTriangle,
  Pause,
  Play,
  Plus,
  RotateCcw,
  ShieldAlert,
  Wrench,
} from "lucide-react";
import type { ConnectionState } from "../hooks/useSwarmTelemetry";
import type { DroneTelemetry, OverviewMetrics } from "../types/telemetry";
import { formatSimTime, getMissionBadge } from "../utils/statusStyles";
import type { WorkspaceView } from "./SidebarNav";

interface TopControlBarProps {
  activeView: WorkspaceView;
  overview: OverviewMetrics;
  drones: DroneTelemetry[];
  connectionState: ConnectionState;
  actionBusy: string | null;
  onStart: () => void;
  onPause: () => void;
  onReset: () => void;
  onGenerateTask: () => void;
  onSimulateFailure: (agentId?: string) => void;
  onRestoreDrone: (agentId?: string) => void;
  onSetSpeed: (speed: number) => void;
}

const VIEW_TITLES: Record<WorkspaceView, string> = {
  COMMAND: "Command Center · Live Operations",
  EFADTO: "EFADTO Distributed Allocation & Fault Recovery",
  COMM_ENERGY: "Event-Triggered Mesh & Energy Management",
  ANALYTICS: "Simulation Performance Analytics & Event Log",
  ARCHITECTURE: "Future Hardware & SITL Integration Blueprint",
};

export function TopControlBar({
  activeView,
  overview,
  drones,
  connectionState,
  actionBusy,
  onStart,
  onPause,
  onReset,
  onGenerateTask,
  onSimulateFailure,
  onRestoreDrone,
  onSetSpeed,
}: TopControlBarProps) {
  const [selectedTarget, setSelectedTarget] = useState<string>("AUTO");

  const hasFaultedOrDropped = drones.some(
    (d) => d.link_dropped || d.status === "SUSPECTED_FAILURE" || d.status === "FAILED"
  );
  const hasHealthy = drones.some(
    (d) => !d.link_dropped && d.status !== "SUSPECTED_FAILURE" && d.status !== "FAILED"
  );

  const wsDot =
    connectionState === "LIVE"
      ? "bg-emerald-400"
      : connectionState === "CONNECTING" || connectionState === "RECONNECTING"
      ? "bg-amber-400"
      : "bg-rose-500";

  return (
    <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-[#080d19]/95 backdrop-blur-md">
      <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-2.5 sm:px-6">
        {/* Left: Workspace Title & Live Telemetry Status */}
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-sm font-semibold tracking-tight text-white sm:text-base">
            {VIEW_TITLES[activeView]}
          </h1>

          <div className="hidden h-4 w-px bg-slate-800 sm:block" />

          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded border border-slate-800 bg-[#060a13] px-2 py-0.5 font-mono text-[10px] font-medium text-slate-300">
              <span className={`h-1.5 w-1.5 rounded-full ${wsDot}`} />
              WS {connectionState}
            </span>

            <span
              className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-[10px] font-semibold ${getMissionBadge(
                overview.mission_status
              )}`}
            >
              {overview.mission_status.replace("_", " ")}
            </span>

            <span className="rounded border border-slate-800 bg-[#060a13] px-2 py-0.5 font-mono text-[11px] tabular-nums text-sky-300">
              T+{formatSimTime(overview.sim_time_s)}
            </span>

            <span className="hidden items-center gap-1 rounded border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 font-mono text-[10px] text-amber-200 xl:inline-flex">
              <AlertTriangle className="h-3 w-3 text-amber-400" />
              SIMULATED ENVIRONMENT
            </span>
          </div>
        </div>

        {/* Right: Precision Flight Operations Controls */}
        <div className="flex flex-wrap items-center gap-2">
          {/* Transport Segmented Group */}
          <div className="inline-flex items-center overflow-hidden rounded-md border border-slate-700/80 bg-[#060a13]">
            <button
              type="button"
              onClick={onStart}
              disabled={actionBusy !== null || (overview.sim_running && !overview.sim_paused)}
              className="inline-flex h-8 items-center gap-1.5 px-2.5 text-xs font-medium text-emerald-300 transition hover:bg-emerald-500/15 disabled:cursor-not-allowed disabled:opacity-40"
              title="Start Simulation"
            >
              <Play className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Start Simulation</span>
            </button>
            <div className="h-4 w-px bg-slate-800" />
            <button
              type="button"
              onClick={onPause}
              disabled={actionBusy !== null || overview.sim_paused}
              className="inline-flex h-8 items-center gap-1.5 px-2.5 text-xs font-medium text-amber-300 transition hover:bg-amber-500/15 disabled:cursor-not-allowed disabled:opacity-40"
              title="Pause Simulation"
            >
              <Pause className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Pause Simulation</span>
            </button>
            <div className="h-4 w-px bg-slate-800" />
            <button
              type="button"
              onClick={onReset}
              disabled={actionBusy !== null}
              className="inline-flex h-8 items-center gap-1.5 px-2.5 text-xs font-medium text-slate-300 transition hover:bg-slate-800 disabled:opacity-40"
              title="Reset Simulation"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Reset Simulation</span>
            </button>
          </div>

          {/* Speed Switcher */}
          <div className="inline-flex h-8 items-center overflow-hidden rounded-md border border-slate-700/80 bg-[#060a13]">
            {[1.0, 2.0].map((spd) => (
              <button
                key={spd}
                type="button"
                onClick={() => onSetSpeed(spd)}
                className={`h-full px-2 font-mono text-[11px] font-medium transition ${
                  Math.abs(overview.sim_speed - spd) < 0.1
                    ? "bg-sky-500/20 text-sky-300"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {spd}x
              </button>
            ))}
          </div>

          {/* Task Generation */}
          <button
            type="button"
            onClick={onGenerateTask}
            disabled={actionBusy !== null}
            className="inline-flex h-8 items-center gap-1.5 rounded-md border border-sky-500/40 bg-sky-500/15 px-3 text-xs font-medium text-sky-200 transition hover:bg-sky-500/25 disabled:opacity-40"
          >
            <Plus className="h-3.5 w-3.5" />
            Generate New Task
          </button>

          {/* Fault Injection & Recovery Group */}
          <div className="inline-flex h-8 items-center overflow-hidden rounded-md border border-slate-700/80 bg-[#060a13]">
            <select
              aria-label="Target Drone for Fault Injection"
              value={selectedTarget}
              onChange={(e) => setSelectedTarget(e.target.value)}
              className="h-full bg-transparent px-2 font-mono text-[11px] text-slate-300 focus:outline-none"
            >
              <option value="AUTO" className="bg-[#0b1220]">
                Auto Target
              </option>
              <option value="DRONE-A" className="bg-[#0b1220]">
                DRONE-A
              </option>
              <option value="DRONE-B" className="bg-[#0b1220]">
                DRONE-B
              </option>
              <option value="DRONE-C" className="bg-[#0b1220]">
                DRONE-C
              </option>
            </select>
            <div className="h-4 w-px bg-slate-800" />
            <button
              type="button"
              onClick={() =>
                onSimulateFailure(selectedTarget === "AUTO" ? undefined : selectedTarget)
              }
              disabled={actionBusy !== null || !hasHealthy}
              className="inline-flex h-full items-center gap-1.5 bg-rose-600/20 px-3 text-xs font-semibold text-rose-200 transition hover:bg-rose-600/35 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ShieldAlert className="h-3.5 w-3.5 text-rose-400" />
              SIMULATE DRONE FAILURE
            </button>
            <div className="h-4 w-px bg-slate-800" />
            <button
              type="button"
              onClick={() =>
                onRestoreDrone(selectedTarget === "AUTO" ? undefined : selectedTarget)
              }
              disabled={actionBusy !== null || !hasFaultedOrDropped}
              className="inline-flex h-full items-center gap-1.5 px-2.5 text-xs font-medium text-emerald-300 transition hover:bg-emerald-500/15 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <Wrench className="h-3.5 w-3.5" />
              Restore Drone Connection
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}
