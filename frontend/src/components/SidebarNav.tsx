import {
  Activity,
  BarChart3,
  Cpu,
  LayoutDashboard,
  RadioTower,
  ShieldCheck,
} from "lucide-react";
import type { DroneTelemetry } from "../types/telemetry";
import { getAgentTone } from "../utils/statusStyles";

export type WorkspaceView =
  | "COMMAND"
  | "EFADTO"
  | "COMM_ENERGY"
  | "ANALYTICS"
  | "ARCHITECTURE";

interface SidebarNavProps {
  activeView: WorkspaceView;
  onSelectView: (view: WorkspaceView) => void;
  drones: DroneTelemetry[];
  faultActive: boolean;
}

const NAV_ITEMS: Array<{
  id: WorkspaceView;
  label: string;
  sub: string;
  icon: typeof LayoutDashboard;
}> = [
  { id: "COMMAND", label: "Command Center", sub: "Map & Live Fleet", icon: LayoutDashboard },
  { id: "EFADTO", label: "EFADTO & Faults", sub: "Bids, Leases & Recovery", icon: ShieldCheck },
  { id: "COMM_ENERGY", label: "Comm & Energy", sub: "Mesh Traffic & Power", icon: RadioTower },
  { id: "ANALYTICS", label: "Analytics & Logs", sub: "Charts & Event Stream", icon: BarChart3 },
  { id: "ARCHITECTURE", label: "System Integration", sub: "ROS 2 · PX4 · ESP32", icon: Cpu },
];

export function SidebarNav({
  activeView,
  onSelectView,
  drones,
  faultActive,
}: SidebarNavProps) {
  return (
    <>
      {/* Desktop Persistent Flight-Ops Rail */}
      <aside className="hidden w-64 shrink-0 flex-col justify-between border-r border-slate-800/80 bg-[#080d19] lg:flex">
        <div>
          {/* Brand Header */}
          <div className="flex h-16 items-center gap-3 border-b border-slate-800/80 px-5">
            <div className="flex h-8 w-8 items-center justify-center rounded-md border border-sky-500/35 bg-sky-500/10">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
                <path
                  d="M12 3L20 19L12 15.5L4 19L12 3Z"
                  stroke="#38BDF8"
                  strokeWidth="1.8"
                  strokeLinejoin="round"
                />
                <circle cx="12" cy="12" r="2" fill="#818CF8" />
              </svg>
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-bold tracking-[0.08em] text-white">
                  SWARM-LOGIX
                </span>
                <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[9px] font-medium text-slate-300">
                  EFADTO
                </span>
              </div>
              <div className="text-[10px] font-medium text-slate-400">
                Decentralized Fleet Console
              </div>
            </div>
          </div>

          {/* Primary Navigation */}
          <div className="px-3 pt-4">
            <div className="px-2 pb-2 text-[10px] font-semibold uppercase tracking-[0.14em] text-slate-500">
              Operations Workspaces
            </div>
            <nav className="space-y-1" aria-label="Primary Sidebar Navigation">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = activeView === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => onSelectView(item.id)}
                    className={`group flex w-full items-center gap-3 rounded-md px-3 py-2 text-left transition ${
                      active
                        ? "bg-sky-500/12 text-white ring-1 ring-inset ring-sky-500/30"
                        : "text-slate-400 hover:bg-slate-800/50 hover:text-slate-200"
                    }`}
                  >
                    <Icon
                      className={`h-4 w-4 shrink-0 ${
                        active ? "text-sky-400" : "text-slate-500 group-hover:text-slate-300"
                      }`}
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-medium">{item.label}</span>
                        {item.id === "EFADTO" && faultActive && (
                          <span className="h-1.5 w-1.5 rounded-full bg-amber-400 animate-pulse" />
                        )}
                      </div>
                      <div className="truncate text-[10px] text-slate-500">{item.sub}</div>
                    </div>
                  </button>
                );
              })}
            </nav>
          </div>

          {/* Persistent Mini Fleet Telemetry */}
          <div className="mt-6 px-3">
            <div className="flex items-center justify-between px-2 pb-2">
              <span className="text-[10px] font-semibold uppercase tracking-[0.14em] text-slate-500">
                Live Agent Nodes
              </span>
              <Activity className="h-3 w-3 text-slate-500" />
            </div>
            <div className="space-y-1.5 rounded-md border border-slate-800/80 bg-[#060a13] p-2">
              {drones.map((drone) => {
                const tone = getAgentTone(drone.status);
                return (
                  <div
                    key={drone.agent_id}
                    className="flex items-center justify-between rounded px-2 py-1.5 text-[11px]"
                  >
                    <div className="flex items-center gap-2">
                      <span className={`h-2 w-2 rounded-full ${tone.dot}`} />
                      <span className="font-mono font-semibold text-slate-200">
                        {drone.agent_id}
                      </span>
                    </div>
                    <div className="flex items-center gap-2 font-mono text-[10px]">
                      <span className="text-slate-400">
                        {drone.current_task_id ?? "IDLE"}
                      </span>
                      <span className={`tabular-nums font-semibold ${tone.text}`}>
                        {drone.battery_pct.toFixed(0)}%
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Bottom Architectural & Telemetry Disclaimer */}
        <div className="border-t border-slate-800/80 p-4 text-[11px]">
          <div className="space-y-2 rounded-md border border-slate-800 bg-[#060a13] p-3">
            <div className="flex items-center justify-between">
              <span className="font-mono text-[10px] font-semibold uppercase tracking-wider text-sky-400">
                Observer Only
              </span>
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
            </div>
            <p className="leading-relaxed text-[10px] text-slate-400">
              Task bids, leases, and recovery run autonomously on distributed agent nodes.
            </p>
            <div className="border-t border-slate-800/80 pt-2 font-mono text-[10px] text-amber-300/90">
              SIMULATED AIRSPACE · NO GPS/PX4
            </div>
          </div>
        </div>
      </aside>

      {/* Tablet / Mobile Compact Top Nav */}
      <div className="flex items-center gap-1.5 overflow-x-auto border-b border-slate-800/80 bg-[#080d19] px-4 py-2 lg:hidden">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activeView === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelectView(item.id)}
              className={`inline-flex shrink-0 items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                active
                  ? "bg-sky-500/15 text-sky-200 ring-1 ring-inset ring-sky-500/35"
                  : "text-slate-400 hover:bg-slate-800/50 hover:text-slate-200"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {item.label}
            </button>
          );
        })}
      </div>
    </>
  );
}
