import type {
  AgentStatus,
  CommStatus,
  MissionState,
  OwnershipStatus,
  TaskPriority,
  TaskStatus,
} from "../types/telemetry";

export function formatSimTime(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  const tenths = Math.floor((seconds % 1) * 10);
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}.${tenths}`;
}

export function formatShortTimestamp(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleTimeString("en-GB", {
    hour12: false,
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export function getAgentTone(status: AgentStatus): {
  badge: string;
  dot: string;
  border: string;
  hex: string;
  text: string;
} {
  switch (status) {
    case "IDLE":
    case "EXECUTING":
    case "RETURNING":
      return {
        badge: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
        dot: "bg-emerald-400",
        border: "border-emerald-500/30",
        hex: "#10b981",
        text: "text-emerald-400",
      };
    case "SUSPECTED_FAILURE":
    case "RECOVERING":
      return {
        badge: "bg-amber-500/15 text-amber-300 border-amber-500/40",
        dot: "bg-amber-400",
        border: "border-amber-500/45",
        hex: "#f59e0b",
        text: "text-amber-400",
      };
    case "FAILED":
      return {
        badge: "bg-rose-500/15 text-rose-300 border-rose-500/45",
        dot: "bg-rose-500",
        border: "border-rose-500/50",
        hex: "#ef4444",
        text: "text-rose-400",
      };
  }
}

export function getCommTone(status: CommStatus): string {
  switch (status) {
    case "LINK_ACTIVE":
      return "text-emerald-300 bg-emerald-500/10 border-emerald-500/30";
    case "DEGRADED":
    case "SYNCING":
      return "text-amber-300 bg-amber-500/10 border-amber-500/35";
    case "TIMEOUT":
    case "DISCONNECTED":
      return "text-rose-300 bg-rose-500/15 border-rose-500/40";
  }
}

export function getBatteryTone(pct: number): {
  bar: string;
  text: string;
  hex: string;
} {
  if (pct < 20) {
    return { bar: "bg-rose-500", text: "text-rose-400", hex: "#ef4444" };
  }
  if (pct < 30) {
    return { bar: "bg-amber-400", text: "text-amber-300", hex: "#f59e0b" };
  }
  return { bar: "bg-emerald-400", text: "text-emerald-300", hex: "#10b981" };
}

export function getPriorityBadge(priority: TaskPriority): string {
  switch (priority) {
    case "CRITICAL":
      return "bg-rose-500/15 text-rose-300 border-rose-500/40";
    case "HIGH":
      return "bg-amber-500/15 text-amber-300 border-amber-500/35";
    case "NORMAL":
      return "bg-sky-500/15 text-sky-300 border-sky-500/35";
    case "LOW":
      return "bg-slate-500/20 text-slate-300 border-slate-500/35";
  }
}

export function getTaskStatusBadge(status: TaskStatus): string {
  switch (status) {
    case "COMPLETED":
      return "bg-emerald-500/15 text-emerald-300 border-emerald-500/35";
    case "IN_PROGRESS":
    case "ASSIGNED":
      return "bg-sky-500/15 text-sky-300 border-sky-500/35";
    case "BIDDING":
      return "bg-violet-500/15 text-violet-300 border-violet-500/40";
    case "REASSIGNING":
      return "bg-amber-500/15 text-amber-300 border-amber-500/40";
    case "AVAILABLE":
      return "bg-slate-500/15 text-slate-300 border-slate-500/30";
  }
}

export function getOwnershipBadge(status: OwnershipStatus): string {
  switch (status) {
    case "VERIFIED":
      return "text-emerald-300 bg-emerald-500/10 border-emerald-500/30";
    case "LEASE_EXPIRED":
    case "CONTESTED":
      return "text-rose-300 bg-rose-500/15 border-rose-500/40";
    case "UNCLAIMED":
      return "text-slate-400 bg-slate-500/10 border-slate-600/30";
  }
}

export function getMissionBadge(state: MissionState): string {
  switch (state) {
    case "ACTIVE":
      return "bg-emerald-500/15 text-emerald-300 border-emerald-500/35";
    case "DEGRADED_RECOVERY":
      return "bg-amber-500/15 text-amber-300 border-amber-500/45";
    case "PAUSED":
    case "STANDBY":
      return "bg-slate-600/20 text-slate-300 border-slate-500/40";
    case "COMPLETED":
      return "bg-violet-500/15 text-violet-300 border-violet-500/40";
  }
}
