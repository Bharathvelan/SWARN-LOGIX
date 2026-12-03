"""Pydantic data models for SWARM-LOGIX decentralized multi-agent coordination."""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal
from pydantic import BaseModel, Field


class AgentStatus(str, Enum):
    IDLE = "IDLE"
    EXECUTING = "EXECUTING"
    RETURNING = "RETURNING"
    SUSPECTED_FAILURE = "SUSPECTED_FAILURE"
    FAILED = "FAILED"
    RECOVERING = "RECOVERING"


class CommStatus(str, Enum):
    LINK_ACTIVE = "LINK_ACTIVE"
    DEGRADED = "DEGRADED"
    TIMEOUT = "TIMEOUT"
    DISCONNECTED = "DISCONNECTED"
    SYNCING = "SYNCING"


class TaskPriority(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    NORMAL = "NORMAL"
    LOW = "LOW"


class TaskStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    BIDDING = "BIDDING"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    REASSIGNING = "REASSIGNING"
    COMPLETED = "COMPLETED"


class OwnershipStatus(str, Enum):
    UNCLAIMED = "UNCLAIMED"
    VERIFIED = "VERIFIED"
    LEASE_EXPIRED = "LEASE_EXPIRED"
    CONTESTED = "CONTESTED"


class MessageType(str, Enum):
    HEARTBEAT = "HEARTBEAT"
    TASK_ANNOUNCEMENT = "TASK_ANNOUNCEMENT"
    TASK_BID = "TASK_BID"
    OWNERSHIP_CLAIM = "OWNERSHIP_CLAIM"
    LEASE_RENEWAL = "LEASE_RENEWAL"
    FAULT_NOTIFICATION = "FAULT_NOTIFICATION"
    REASSIGNMENT = "REASSIGNMENT"


class ActivityEventType(str, Enum):
    AGENT_CONNECTED = "AGENT_CONNECTED"
    TASK_CREATED = "TASK_CREATED"
    TASK_BID_SUBMITTED = "TASK_BID_SUBMITTED"
    TASK_OWNERSHIP_AWARDED = "TASK_OWNERSHIP_AWARDED"
    HEARTBEAT_MISSED = "HEARTBEAT_MISSED"
    HEARTBEAT_TIMEOUT = "HEARTBEAT_TIMEOUT"
    AGENT_SUSPECTED_FAILURE = "AGENT_SUSPECTED_FAILURE"
    AGENT_FAILED = "AGENT_FAILED"
    LEASE_EXPIRED = "LEASE_EXPIRED"
    TASK_REASSIGNED = "TASK_REASSIGNED"
    MISSION_COMPLETED = "MISSION_COMPLETED"
    AGENT_RESTORED = "AGENT_RESTORED"
    LOW_BATTERY_WARNING = "LOW_BATTERY_WARNING"
    SIMULATION_STATE = "SIMULATION_STATE"


class MissionState(str, Enum):
    STANDBY = "STANDBY"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    DEGRADED_RECOVERY = "DEGRADED_RECOVERY"
    COMPLETED = "COMPLETED"


class Position3D(BaseModel):
    x: float
    y: float
    z: float


class Waypoint(BaseModel):
    id: str
    name: str
    zone: str
    kind: Literal["depot", "delivery"]
    position: Position3D


class TaskBid(BaseModel):
    bid_id: str
    task_id: str
    agent_id: str
    eligible: bool
    eligibility_reason: str
    score: float
    battery_pct: float
    distance_m: float
    workload: int
    timestamp: str
    round_id: int


class TaskRecord(BaseModel):
    task_id: str
    title: str
    priority: TaskPriority
    pickup_zone: str
    dropoff_zone: str
    pickup_position: Position3D
    dropoff_position: Position3D
    distance_m: float
    estimated_energy_pct: float
    estimated_energy_wh: float
    assigned_drone: str | None = None
    owner_id: str | None = None
    ownership_status: OwnershipStatus = OwnershipStatus.UNCLAIMED
    version: int = 1
    lease_ttl_s: float = 6.0
    lease_remaining_s: float = 0.0
    lease_expires_at: float | None = None
    status: TaskStatus = TaskStatus.AVAILABLE
    progress_pct: float = 0.0
    created_at: str
    assigned_at: str | None = None
    completed_at: str | None = None
    execution_time_s: float | None = None
    reassignment_count: int = 0
    recent_bids: list[TaskBid] = Field(default_factory=list)


class DroneTelemetry(BaseModel):
    agent_id: str
    callsign: str
    status: AgentStatus
    operational_label: str
    battery_pct: float
    energy_consumed_wh: float
    battery_capacity_wh: float
    estimated_remaining_range_m: float
    estimated_remaining_tasks: int
    low_battery_warning: bool
    battery_eligibility: str
    current_task_id: str | None = None
    current_phase: str
    position: Position3D
    home_position: Position3D
    target_position: Position3D | None = None
    cruise_altitude_m: float
    heading_deg: float
    speed_mps: float
    comm_status: CommStatus
    last_heartbeat_ts: str
    heartbeat_age_s: float
    missed_heartbeats: int
    mission_progress_pct: float
    active_time_s: float
    idle_time_s: float
    faulted_time_s: float
    tasks_completed: int
    active_task_count: int
    link_dropped: bool = False
    trail: list[Position3D] = Field(default_factory=list)


class CommStats(BaseModel):
    total_messages: int
    heartbeat_messages: int
    task_allocation_messages: int
    fault_notifications: int
    reassignment_messages: int
    periodic_baseline_messages: int
    bandwidth_saving_pct: float
    periodic_baseline_rate_hz: float
    comm_mode_label: str


class CommSeriesPoint(BaseModel):
    t_sec: float
    time_label: str
    event_triggered_cumulative: int
    periodic_baseline_cumulative: int
    event_rate_msg_s: float
    periodic_rate_msg_s: float
    heartbeats: int
    allocations: int
    faults: int
    reassignments: int


class FaultRecoveryStep(BaseModel):
    step: int
    key: str
    label: str
    status: Literal["pending", "active", "done"]
    detail: str


class FaultRecoverySnapshot(BaseModel):
    active: bool
    target_agent_id: str | None = None
    stage: str
    missed_heartbeats: int = 0
    heartbeat_age_s: float = 0.0
    suspected_at: str | None = None
    confirmed_at: str | None = None
    recovered_at: str | None = None
    recovery_duration_ms: float | None = None
    affected_tasks: list[str] = Field(default_factory=list)
    replacement_agent_id: str | None = None
    winning_bid_score: float | None = None
    steps: list[FaultRecoveryStep] = Field(default_factory=list)


class FaultRecoveryMetric(BaseModel):
    event_id: str
    failed_agent_id: str
    replacement_agent_id: str
    task_id: str
    detection_ms: float
    reassignment_ms: float
    total_recovery_ms: float
    timestamp: str


class AgentUtilizationPoint(BaseModel):
    agent_id: str
    utilization_pct: float
    active_s: float
    idle_s: float
    faulted_s: float
    tasks_completed: int


class BatteryHistoryPoint(BaseModel):
    t_sec: float
    time_label: str
    drone_a: float
    drone_b: float
    drone_c: float


class CompletionHistoryPoint(BaseModel):
    t_sec: float
    time_label: str
    completed: int
    pending: int
    in_progress: int
    total: int


class TaskExecutionMetric(BaseModel):
    task_id: str
    drone_id: str
    duration_s: float
    energy_wh: float
    priority: str
    reassigned: bool


class AnalyticsSnapshot(BaseModel):
    data_disclaimer: str = (
        "SIMULATION DATA — Generated inside synthetic EFADTO environment; not validated physical flight benchmark."
    )
    task_completion_rate_pct: float
    avg_fault_recovery_ms: float
    avg_mission_execution_s: float
    comm_overhead_reduction_pct: float
    agent_utilization: list[AgentUtilizationPoint]
    battery_history: list[BatteryHistoryPoint]
    completion_history: list[CompletionHistoryPoint]
    recovery_history: list[FaultRecoveryMetric]
    task_execution_history: list[TaskExecutionMetric]


class ActivityLogEntry(BaseModel):
    id: str
    timestamp: str
    sim_time_s: float
    category: Literal["SYSTEM", "EFADTO", "FAULTS", "MISSIONS"]
    event_type: ActivityEventType
    severity: Literal["info", "success", "warning", "error"]
    agent_id: str | None = None
    task_id: str | None = None
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class OverviewMetrics(BaseModel):
    total_agents: int
    active_agents: int
    suspected_agents: int
    failed_agents: int
    available_tasks: int
    completed_tasks: int
    pending_tasks: int
    in_progress_tasks: int
    network_status: str
    mission_status: MissionState
    sim_running: bool
    sim_paused: bool
    sim_time_s: float
    sim_speed: float
    environment_mode: str = "SIMULATED_ENVIRONMENT"
    coordinator_mode: str = "DECENTRALIZED_EFADTO_PEER_CONSENSUS"


class SimulationSnapshot(BaseModel):
    overview: OverviewMetrics
    drones: list[DroneTelemetry]
    waypoints: list[Waypoint]
    tasks: list[TaskRecord]
    recent_bids: list[TaskBid]
    comm_stats: CommStats
    comm_series: list[CommSeriesPoint]
    fault_recovery: FaultRecoverySnapshot
    analytics: AnalyticsSnapshot
    activity_log: list[ActivityLogEntry]


class SimulateFailureRequest(BaseModel):
    agent_id: str | None = Field(
        default=None,
        description="Optional specific agent ID (DRONE-A, DRONE-B, DRONE-C). If omitted, selects an active drone (preferring one currently executing a task).",
    )


class RestoreDroneRequest(BaseModel):
    agent_id: str | None = Field(
        default=None,
        description="Optional agent ID to restore. If omitted, restores all suspected/failed drones.",
    )


class GenerateTaskRequest(BaseModel):
    priority: TaskPriority | None = None


class SpeedRequest(BaseModel):
    speed: float = Field(ge=0.5, le=4.0, default=1.0)
