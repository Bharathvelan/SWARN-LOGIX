"""Autonomous decentralized DroneAgent implementation for SWARM-LOGIX."""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from .communication import CommunicationBus
from .models import (
    AgentStatus,
    CommStatus,
    DroneTelemetry,
    MessageType,
    OwnershipStatus,
    Position3D,
    TaskBid,
    TaskPriority,
    TaskRecord,
    TaskStatus,
)
from .sample_data import distance_3d
from .tasks import BATTERY_CAPACITY_WH, ENERGY_PCT_PER_METER, utc_now_iso


LOW_BATTERY_WARNING_PCT = 30.0
CRITICAL_RESERVE_PCT = 15.0
CRUISE_SPEED_MPS = 28.0
HEARTBEAT_INTERVAL_S = 1.2
LEASE_RENEW_THRESHOLD_S = 1.7

PRIORITY_BONUS = {
    TaskPriority.CRITICAL: 22.0,
    TaskPriority.HIGH: 12.0,
    TaskPriority.NORMAL: 4.0,
    TaskPriority.LOW: 0.0,
}


@dataclass
class DroneAgent:
    """
    Autonomous drone agent executing decentralized bidding, flight kinematics,
    battery/energy modeling, lease renewal, and heartbeat reporting.
    """

    agent_id: str
    callsign: str
    home_position: Position3D
    cruise_altitude_m: float
    battery_pct: float = 95.0
    battery_capacity_wh: float = BATTERY_CAPACITY_WH
    energy_consumed_wh: float = 0.0
    position: Position3D = field(default_factory=lambda: Position3D(x=0.0, y=0.0, z=0.0))
    target_position: Position3D | None = None
    heading_deg: float = 0.0
    speed_mps: float = 0.0
    status: AgentStatus = AgentStatus.IDLE
    comm_status: CommStatus = CommStatus.LINK_ACTIVE
    current_task_id: str | None = None
    current_phase: str = "Standby at Home Depot"
    mission_progress_pct: float = 0.0
    pickup_reached: bool = False
    last_heartbeat_ts: str = field(default_factory=utc_now_iso)
    last_heartbeat_sim_t: float = 0.0
    missed_heartbeats: int = 0
    link_dropped: bool = False
    low_battery_alert_emitted: bool = False
    active_time_s: float = 0.0
    idle_time_s: float = 0.0
    faulted_time_s: float = 0.0
    tasks_completed: int = 0
    queued_task_ids: list[str] = field(default_factory=list)
    trail: list[Position3D] = field(default_factory=list)
    local_task_versions: dict[str, int] = field(default_factory=dict)
    _leg_total_distance_m: float = 0.0
    _leg_traveled_m: float = 0.0
    _last_trail_sim_t: float = -10.0

    def __post_init__(self) -> None:
        self.position = Position3D(
            x=self.home_position.x,
            y=self.home_position.y,
            z=self.home_position.z,
        )
        self.trail = [Position3D(x=self.position.x, y=self.position.y, z=self.position.z)]

    def is_healthy_for_work(self) -> bool:
        return (
            not self.link_dropped
            and self.status not in (AgentStatus.SUSPECTED_FAILURE, AgentStatus.FAILED, AgentStatus.RECOVERING)
            and self.battery_pct > CRITICAL_RESERVE_PCT
        )

    def battery_eligibility_label(self) -> str:
        if self.status in (AgentStatus.SUSPECTED_FAILURE, AgentStatus.FAILED):
            return "OFFLINE (FAULT)"
        if self.battery_pct <= CRITICAL_RESERVE_PCT:
            return "INELIGIBLE (CRITICAL RESERVE)"
        if self.battery_pct < LOW_BATTERY_WARNING_PCT:
            return "LIMITED (LOW BATTERY)"
        return "ELIGIBLE (NOMINAL)"

    def estimated_remaining_range_m(self) -> float:
        usable_pct = max(0.0, self.battery_pct - CRITICAL_RESERVE_PCT)
        return round(usable_pct / ENERGY_PCT_PER_METER, 1)

    def estimated_remaining_tasks(self) -> int:
        avg_task_pct = 15.0
        usable_pct = max(0.0, self.battery_pct - CRITICAL_RESERVE_PCT)
        return int(usable_pct // avg_task_pct)

    def evaluate_bid(
        self,
        task: TaskRecord,
        active_workload: int,
        round_id: int,
        allow_queued: bool = False,
    ) -> TaskBid:
        """
        Decentralized local bidding policy:
        Each drone independently checks its health, workload, and energy margin before bidding.
        """
        approach_m = distance_3d(self.position, task.pickup_position)
        total_mission_m = approach_m + task.distance_m
        required_pct = round(total_mission_m * ENERGY_PCT_PER_METER + 3.0, 1)
        # Account for energy already committed to current/queued work
        committed_pct = active_workload * 12.0
        reserve_after = self.battery_pct - required_pct - committed_pct
        max_workload = 1 if allow_queued else 0

        eligible = True
        reason = f"Healthy; post-task reserve {reserve_after:.1f}% >= {CRITICAL_RESERVE_PCT:.0f}%"

        if self.link_dropped or self.status in (
            AgentStatus.SUSPECTED_FAILURE,
            AgentStatus.FAILED,
            AgentStatus.RECOVERING,
        ):
            eligible = False
            reason = f"Ineligible: agent status is {self.status.value}"
        elif active_workload > max_workload:
            eligible = False
            reason = f"Ineligible: workload {active_workload} exceeds queue limit ({self.current_task_id or 'busy'})"
        elif reserve_after < CRITICAL_RESERVE_PCT:
            eligible = False
            reason = (
                f"Ineligible: needs {required_pct:.1f}% + {CRITICAL_RESERVE_PCT:.0f}% reserve "
                f"(has {self.battery_pct:.1f}%)"
            )

        if not eligible:
            score = 0.0
        else:
            # Multi-factor decentralized utility score:
            # - Battery health (0..45)
            # - Proximity / low travel distance (0..45)
            # - Workload penalty (idle=20, 1 active=4)
            # - Priority responsiveness weight
            battery_factor = (self.battery_pct / 100.0) * 45.0
            distance_factor = max(0.0, 45.0 * (1.0 - min(total_mission_m, 1400.0) / 1400.0))
            workload_factor = 20.0 if active_workload == 0 else max(0.0, 4.0 - (active_workload - 1) * 4.0)
            priority_factor = PRIORITY_BONUS.get(task.priority, 0.0) * 0.25
            score = round(battery_factor + distance_factor + workload_factor + priority_factor, 2)

        return TaskBid(
            bid_id=f"BID-{round_id:03d}-{self.agent_id[-1]}",
            task_id=task.task_id,
            agent_id=self.agent_id,
            eligible=eligible,
            eligibility_reason=reason,
            score=score,
            battery_pct=round(self.battery_pct, 1),
            distance_m=round(total_mission_m, 1),
            workload=active_workload,
            timestamp=utc_now_iso(),
            round_id=round_id,
        )

    def emit_heartbeat(self, sim_time_s: float, bus: CommunicationBus) -> None:
        if self.link_dropped:
            return
        self.last_heartbeat_sim_t = sim_time_s
        self.last_heartbeat_ts = utc_now_iso()
        self.missed_heartbeats = 0
        bus.emit(
            msg_type=MessageType.HEARTBEAT,
            sender_id=self.agent_id,
            sim_time_s=sim_time_s,
            recipient_id="BROADCAST",
            payload={
                "status": self.status.value,
                "battery_pct": round(self.battery_pct, 1),
                "task_id": self.current_task_id,
            },
        )

    def assign_task_locally(self, task: TaskRecord) -> None:
        self.local_task_versions[task.task_id] = task.version
        if self.current_task_id is not None and self.current_task_id != task.task_id:
            if task.task_id not in self.queued_task_ids:
                self.queued_task_ids.append(task.task_id)
            return

        self.current_task_id = task.task_id
        self.status = AgentStatus.EXECUTING
        self.pickup_reached = False
        self.target_position = Position3D(
            x=task.pickup_position.x,
            y=task.pickup_position.y,
            z=self.cruise_altitude_m,
        )
        self._leg_total_distance_m = max(
            1.0,
            distance_3d(self.position, task.pickup_position)
            + distance_3d(task.pickup_position, task.dropoff_position),
        )
        self._leg_traveled_m = 0.0
        self.mission_progress_pct = round(task.progress_pct, 1)
        self.current_phase = f"En route to pickup ({task.pickup_zone.split(' ')[0]})"

    def release_task_locally(self) -> None:
        self.current_task_id = None
        self.target_position = None
        self.pickup_reached = False
        self.mission_progress_pct = 0.0
        if not self.link_dropped and self.status not in (
            AgentStatus.SUSPECTED_FAILURE,
            AgentStatus.FAILED,
        ):
            self.status = AgentStatus.RETURNING
            self.current_phase = "Returning to Home Depot"
            self.target_position = Position3D(
                x=self.home_position.x,
                y=self.home_position.y,
                z=self.home_position.z,
            )

    def step(
        self,
        dt_s: float,
        sim_time_s: float,
        tasks_by_id: dict[str, TaskRecord],
        bus: CommunicationBus,
    ) -> dict:
        """
        Advance drone physics, battery consumption, lease renewal, and event-triggered heartbeats.
        Returns transition flags for activity logging.
        """
        events: dict = {"completed_task": None, "low_battery": False}

        if self.status in (AgentStatus.SUSPECTED_FAILURE, AgentStatus.FAILED):
            self.faulted_time_s += dt_s
            self.speed_mps = 0.0
            return events

        if self.link_dropped:
            # Link dropped before peers detect timeout: drone is physically unresponsive on network
            self.faulted_time_s += dt_s
            self.speed_mps = 0.0
            return events

        # Event-triggered heartbeat keepalive
        if (sim_time_s - self.last_heartbeat_sim_t) >= HEARTBEAT_INTERVAL_S:
            self.emit_heartbeat(sim_time_s, bus)

        # Recovering state briefly syncs then turns IDLE
        if self.status == AgentStatus.RECOVERING:
            self.idle_time_s += dt_s
            self.status = AgentStatus.IDLE
            self.comm_status = CommStatus.LINK_ACTIVE
            self.current_phase = "Re-synchronized; Standby"
            return events

        # Renew leases on any locally queued backup tasks owned by this healthy agent
        valid_queue: list[str] = []
        for q_tid in self.queued_task_ids:
            q_task = tasks_by_id.get(q_tid)
            if (
                q_task
                and q_task.owner_id == self.agent_id
                and q_task.ownership_status == OwnershipStatus.VERIFIED
                and q_task.status != TaskStatus.COMPLETED
            ):
                valid_queue.append(q_tid)
                if q_task.lease_expires_at is not None:
                    rem = q_task.lease_expires_at - sim_time_s
                    if 0 < rem <= LEASE_RENEW_THRESHOLD_S:
                        q_task.lease_expires_at = sim_time_s + q_task.lease_ttl_s
                        q_task.lease_remaining_s = q_task.lease_ttl_s
                        bus.emit(
                            msg_type=MessageType.LEASE_RENEWAL,
                            sender_id=self.agent_id,
                            sim_time_s=sim_time_s,
                            recipient_id="BROADCAST",
                            payload={"task_id": q_task.task_id, "version": q_task.version},
                        )
        self.queued_task_ids = valid_queue

        # Promote queued backup task if current task slot is empty
        if self.current_task_id is None and self.queued_task_ids:
            next_tid = self.queued_task_ids.pop(0)
            self.assign_task_locally(tasks_by_id[next_tid])

        # Execute active task if valid ownership holds
        if self.current_task_id and self.current_task_id in tasks_by_id:
            task = tasks_by_id[self.current_task_id]
            # Validate decentralized ownership & lease before acting
            if (
                task.owner_id != self.agent_id
                or task.ownership_status != OwnershipStatus.VERIFIED
                or task.status == TaskStatus.COMPLETED
            ):
                self.release_task_locally()
            else:
                self.active_time_s += dt_s
                # Lease renewal if running low on lease window
                if task.lease_expires_at is not None:
                    remaining = task.lease_expires_at - sim_time_s
                    if remaining <= LEASE_RENEW_THRESHOLD_S and remaining > 0:
                        task.lease_expires_at = sim_time_s + task.lease_ttl_s
                        task.lease_remaining_s = task.lease_ttl_s
                        bus.emit(
                            msg_type=MessageType.LEASE_RENEWAL,
                            sender_id=self.agent_id,
                            sim_time_s=sim_time_s,
                            recipient_id="BROADCAST",
                            payload={"task_id": task.task_id, "version": task.version},
                        )

                task.status = TaskStatus.IN_PROGRESS
                # Move along pickup -> dropoff path
                if not self.pickup_reached:
                    dest = Position3D(
                        x=task.pickup_position.x,
                        y=task.pickup_position.y,
                        z=self.cruise_altitude_m,
                    )
                    arrived = self._move_toward(dest, dt_s, sim_time_s)
                    if arrived:
                        self.pickup_reached = True
                        self.current_phase = f"Delivering payload to {task.dropoff_zone.split(' ')[0]}"
                else:
                    dest = Position3D(
                        x=task.dropoff_position.x,
                        y=task.dropoff_position.y,
                        z=task.dropoff_position.z + 4.0,
                    )
                    arrived = self._move_toward(dest, dt_s, sim_time_s)
                    if arrived:
                        task.progress_pct = 100.0
                        task.status = TaskStatus.COMPLETED
                        task.completed_at = utc_now_iso()
                        task.lease_remaining_s = 0.0
                        self.tasks_completed += 1
                        self.current_task_id = None
                        self.pickup_reached = False
                        self.mission_progress_pct = 100.0
                        if self.queued_task_ids:
                            next_tid = self.queued_task_ids.pop(0)
                            next_task = tasks_by_id.get(next_tid)
                            if (
                                next_task
                                and next_task.owner_id == self.agent_id
                                and next_task.status != TaskStatus.COMPLETED
                            ):
                                self.assign_task_locally(next_task)
                                events["completed_task"] = task
                                return events
                        self.status = AgentStatus.RETURNING
                        self.current_phase = "Delivery verified; Returning to Depot"
                        self.target_position = Position3D(
                            x=self.home_position.x,
                            y=self.home_position.y,
                            z=self.home_position.z,
                        )
                        events["completed_task"] = task
                        return events

                # Progress update (keep monotonic if reassigned mid-flight)
                if self.pickup_reached:
                    rem_dropoff = distance_3d(self.position, task.dropoff_position)
                    dropoff_ratio = 1.0 - min(1.0, rem_dropoff / max(1.0, task.distance_m))
                    pct = max(task.progress_pct, 42.0 + dropoff_ratio * 58.0)
                else:
                    leg_init = max(1.0, distance_3d(self.home_position, task.pickup_position))
                    rem_pickup = distance_3d(self.position, task.pickup_position)
                    pickup_ratio = 1.0 - min(1.0, rem_pickup / leg_init)
                    pct = max(task.progress_pct, min(40.0, pickup_ratio * 40.0))

                task.progress_pct = round(min(99.0, pct), 1)
                self.mission_progress_pct = task.progress_pct
                return events

        # Returning home when no task assigned
        if self.status == AgentStatus.RETURNING:
            self.idle_time_s += dt_s
            arrived = self._move_toward(self.home_position, dt_s, sim_time_s, speed_scale=0.85)
            if arrived:
                self.status = AgentStatus.IDLE
                self.speed_mps = 0.0
                self.target_position = None
                self.mission_progress_pct = 0.0
                self.current_phase = "Standby at Home Depot"
            return events

        # Idle at depot (slow dock recharge only if critically low < 20%)
        self.idle_time_s += dt_s
        self.speed_mps = 0.0
        if self.battery_pct < 20.0:
            self.battery_pct = min(85.0, self.battery_pct + 1.8 * dt_s)
            self.current_phase = "Depot Fast-Swap / Charging"
            if self.battery_pct >= LOW_BATTERY_WARNING_PCT:
                self.low_battery_alert_emitted = False
        else:
            self.current_phase = "Standby at Home Depot"

        if self.battery_pct < LOW_BATTERY_WARNING_PCT and not self.low_battery_alert_emitted:
            self.low_battery_alert_emitted = True
            events["low_battery"] = True

        return events

    def _move_toward(
        self,
        dest: Position3D,
        dt_s: float,
        sim_time_s: float,
        speed_scale: float = 1.0,
    ) -> bool:
        self.target_position = dest
        dx = dest.x - self.position.x
        dy = dest.y - self.position.y
        dz = dest.z - self.position.z
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)

        if dist <= 6.0:
            self.position = Position3D(x=round(dest.x, 1), y=round(dest.y, 1), z=round(dest.z, 1))
            self.speed_mps = 0.0
            self._append_trail(sim_time_s)
            return True

        speed = CRUISE_SPEED_MPS * speed_scale
        step_dist = min(dist, speed * dt_s)
        ratio = step_dist / dist

        self.position = Position3D(
            x=round(self.position.x + dx * ratio, 1),
            y=round(self.position.y + dy * ratio, 1),
            z=round(self.position.z + dz * ratio, 1),
        )
        self.speed_mps = round(speed, 1)
        self.heading_deg = round((math.degrees(math.atan2(dx, dy)) + 360.0) % 360.0, 1)

        # Consume simulated battery energy proportional to step distance
        pct_used = step_dist * ENERGY_PCT_PER_METER
        self.battery_pct = round(max(5.0, self.battery_pct - pct_used), 2)
        self.energy_consumed_wh = round(
            self.energy_consumed_wh + (pct_used / 100.0) * self.battery_capacity_wh, 2
        )

        if self.battery_pct < LOW_BATTERY_WARNING_PCT and not self.low_battery_alert_emitted:
            self.low_battery_alert_emitted = True

        self._append_trail(sim_time_s)
        return False

    def _append_trail(self, sim_time_s: float) -> None:
        if (sim_time_s - self._last_trail_sim_t) < 0.75:
            return
        self._last_trail_sim_t = sim_time_s
        self.trail.append(Position3D(x=self.position.x, y=self.position.y, z=self.position.z))
        if len(self.trail) > 36:
            self.trail = self.trail[-36:]

    def to_telemetry(self, sim_time_s: float) -> DroneTelemetry:
        hb_age = max(0.0, round(sim_time_s - self.last_heartbeat_sim_t, 2))
        op_labels = {
            AgentStatus.IDLE: "HEALTHY · STANDBY",
            AgentStatus.EXECUTING: "HEALTHY · EXECUTING",
            AgentStatus.RETURNING: "HEALTHY · RETURNING",
            AgentStatus.SUSPECTED_FAILURE: "WARNING · SUSPECTED FAILURE",
            AgentStatus.FAILED: "CRITICAL · FAILED",
            AgentStatus.RECOVERING: "SYNCING · RECOVERING",
        }
        return DroneTelemetry(
            agent_id=self.agent_id,
            callsign=self.callsign,
            status=self.status,
            operational_label=op_labels[self.status],
            battery_pct=round(self.battery_pct, 1),
            energy_consumed_wh=round(self.energy_consumed_wh, 1),
            battery_capacity_wh=self.battery_capacity_wh,
            estimated_remaining_range_m=self.estimated_remaining_range_m(),
            estimated_remaining_tasks=self.estimated_remaining_tasks(),
            low_battery_warning=self.battery_pct < LOW_BATTERY_WARNING_PCT,
            battery_eligibility=self.battery_eligibility_label(),
            current_task_id=self.current_task_id,
            current_phase=self.current_phase,
            position=self.position,
            home_position=self.home_position,
            target_position=self.target_position,
            cruise_altitude_m=self.cruise_altitude_m,
            heading_deg=self.heading_deg,
            speed_mps=self.speed_mps,
            comm_status=self.comm_status,
            last_heartbeat_ts=self.last_heartbeat_ts,
            heartbeat_age_s=hb_age,
            missed_heartbeats=self.missed_heartbeats,
            mission_progress_pct=round(self.mission_progress_pct, 1),
            active_time_s=round(self.active_time_s, 1),
            idle_time_s=round(self.idle_time_s, 1),
            faulted_time_s=round(self.faulted_time_s, 1),
            tasks_completed=self.tasks_completed,
            active_task_count=(1 if self.current_task_id else 0) + len(self.queued_task_ids),
            link_dropped=self.link_dropped,
            trail=list(self.trail),
        )
