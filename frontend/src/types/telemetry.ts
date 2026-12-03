export type AgentStatus =
  | "IDLE"
  | "EXECUTING"
  | "RETURNING"
  | "SUSPECTED_FAILURE"
  | "FAILED"
  | "RECOVERING";

export type CommStatus =
  | "LINK_ACTIVE"
  | "DEGRADED"
  | "TIMEOUT"
  | "DISCONNECTED"
  | "SYNCING";

export type TaskPriority = "CRITICAL" | "HIGH" | "NORMAL" | "LOW";

export type TaskStatus =
  | "AVAILABLE"
  | "BIDDING"
  | "ASSIGNED"
  | "IN_PROGRESS"
  | "REASSIGNING"
  | "COMPLETED";

export type OwnershipStatus =
  | "UNCLAIMED"
  | "VERIFIED"
  | "LEASE_EXPIRED"
  | "CONTESTED";

export type MissionState =
  | "STANDBY"
  | "ACTIVE"
  | "PAUSED"
  | "DEGRADED_RECOVERY"
  | "COMPLETED";

export interface Position3D {
  x: number;
  y: number;
  z: number;
}

export interface Waypoint {
  id: string;
  name: string;
  zone: string;
  kind: "depot" | "delivery";
  position: Position3D;
}

export interface TaskBid {
  bid_id: string;
  task_id: string;
  agent_id: string;
  eligible: boolean;
  eligibility_reason: string;
  score: number;
  battery_pct: number;
  distance_m: number;
  workload: number;
  timestamp: string;
  round_id: number;
}

export interface TaskRecord {
  task_id: string;
  title: string;
  priority: TaskPriority;
  pickup_zone: string;
  dropoff_zone: string;
  pickup_position: Position3D;
  dropoff_position: Position3D;
  distance_m: number;
  estimated_energy_pct: number;
  estimated_energy_wh: number;
  assigned_drone: string | null;
  owner_id: string | null;
  ownership_status: OwnershipStatus;
  version: number;
  lease_ttl_s: number;
  lease_remaining_s: number;
  lease_expires_at: number | null;
  status: TaskStatus;
  progress_pct: number;
  created_at: string;
  assigned_at: string | null;
  completed_at: string | null;
  execution_time_s: number | null;
  reassignment_count: number;
  recent_bids: TaskBid[];
}

export interface DroneTelemetry {
  agent_id: string;
  callsign: string;
  status: AgentStatus;
  operational_label: string;
  battery_pct: number;
  energy_consumed_wh: number;
  battery_capacity_wh: number;
  estimated_remaining_range_m: number;
  estimated_remaining_tasks: number;
  low_battery_warning: boolean;
  battery_eligibility: string;
  current_task_id: string | null;
  current_phase: string;
  position: Position3D;
  home_position: Position3D;
  target_position: Position3D | null;
  cruise_altitude_m: number;
  heading_deg: number;
  speed_mps: number;
  comm_status: CommStatus;
  last_heartbeat_ts: string;
  heartbeat_age_s: number;
  missed_heartbeats: number;
  mission_progress_pct: number;
  active_time_s: number;
  idle_time_s: number;
  faulted_time_s: number;
  tasks_completed: number;
  active_task_count: number;
  link_dropped: boolean;
  trail: Position3D[];
}

export interface CommStats {
  total_messages: number;
  heartbeat_messages: number;
  task_allocation_messages: number;
  fault_notifications: number;
  reassignment_messages: number;
  periodic_baseline_messages: number;
  bandwidth_saving_pct: number;
  periodic_baseline_rate_hz: number;
  comm_mode_label: string;
}

export interface CommSeriesPoint {
  t_sec: number;
  time_label: string;
  event_triggered_cumulative: number;
  periodic_baseline_cumulative: number;
  event_rate_msg_s: number;
  periodic_rate_msg_s: number;
  heartbeats: number;
  allocations: number;
  faults: number;
  reassignments: number;
}

export interface FaultRecoveryStep {
  step: number;
  key: string;
  label: string;
  status: "pending" | "active" | "done";
  detail: string;
}

export interface FaultRecoverySnapshot {
  active: boolean;
  target_agent_id: string | null;
  stage: string;
  missed_heartbeats: number;
  heartbeat_age_s: number;
  suspected_at: string | null;
  confirmed_at: string | null;
  recovered_at: string | null;
  recovery_duration_ms: number | null;
  affected_tasks: string[];
  replacement_agent_id: string | null;
  winning_bid_score: number | null;
  steps: FaultRecoveryStep[];
}

export interface FaultRecoveryMetric {
  event_id: string;
  failed_agent_id: string;
  replacement_agent_id: string;
  task_id: string;
  detection_ms: number;
  reassignment_ms: number;
  total_recovery_ms: number;
  timestamp: string;
}

export interface AgentUtilizationPoint {
  agent_id: string;
  utilization_pct: number;
  active_s: number;
  idle_s: number;
  faulted_s: number;
  tasks_completed: number;
}

export interface BatteryHistoryPoint {
  t_sec: number;
  time_label: string;
  drone_a: number;
  drone_b: number;
  drone_c: number;
}

export interface CompletionHistoryPoint {
  t_sec: number;
  time_label: string;
  completed: number;
  pending: number;
  in_progress: number;
  total: number;
}

export interface TaskExecutionMetric {
  task_id: string;
  drone_id: string;
  duration_s: number;
  energy_wh: number;
  priority: string;
  reassigned: boolean;
}

export interface AnalyticsSnapshot {
  data_disclaimer: string;
  task_completion_rate_pct: number;
  avg_fault_recovery_ms: number;
  avg_mission_execution_s: number;
  comm_overhead_reduction_pct: number;
  agent_utilization: AgentUtilizationPoint[];
  battery_history: BatteryHistoryPoint[];
  completion_history: CompletionHistoryPoint[];
  recovery_history: FaultRecoveryMetric[];
  task_execution_history: TaskExecutionMetric[];
}

export interface ActivityLogEntry {
  id: string;
  timestamp: string;
  sim_time_s: number;
  category: "SYSTEM" | "EFADTO" | "FAULTS" | "MISSIONS";
  event_type: string;
  severity: "info" | "success" | "warning" | "error";
  agent_id: string | null;
  task_id: string | null;
  message: string;
  details: Record<string, unknown>;
}

export interface OverviewMetrics {
  total_agents: number;
  active_agents: number;
  suspected_agents: number;
  failed_agents: number;
  available_tasks: number;
  completed_tasks: number;
  pending_tasks: number;
  in_progress_tasks: number;
  network_status: string;
  mission_status: MissionState;
  sim_running: boolean;
  sim_paused: boolean;
  sim_time_s: number;
  sim_speed: number;
  environment_mode: string;
  coordinator_mode: string;
}

export interface SimulationSnapshot {
  overview: OverviewMetrics;
  drones: DroneTelemetry[];
  waypoints: Waypoint[];
  tasks: TaskRecord[];
  recent_bids: TaskBid[];
  comm_stats: CommStats;
  comm_series: CommSeriesPoint[];
  fault_recovery: FaultRecoverySnapshot;
  analytics: AnalyticsSnapshot;
  activity_log: ActivityLogEntry[];
}
