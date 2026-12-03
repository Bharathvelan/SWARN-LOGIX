"""Peer-based heartbeat monitoring, non-immediate fault detection, and task recovery."""

from __future__ import annotations

from dataclasses import dataclass, field
from .agents import DroneAgent
from .communication import CommunicationBus
from .models import (
    ActivityEventType,
    AgentStatus,
    CommStatus,
    FaultRecoveryMetric,
    FaultRecoverySnapshot,
    FaultRecoveryStep,
    MessageType,
    OwnershipStatus,
    TaskRecord,
    TaskStatus,
)
from .tasks import utc_now_iso


FIRST_MISS_THRESHOLD_S = 2.0
SUSPECTED_FAILURE_THRESHOLD_S = 3.2
CONFIRMED_FAILURE_THRESHOLD_S = 7.5


@dataclass
class FaultIncidentState:
    active: bool = False
    target_agent_id: str | None = None
    stage: str = "NOMINAL"
    failure_injected_sim_t: float | None = None
    suspected_sim_t: float | None = None
    suspected_at: str | None = None
    confirmed_at: str | None = None
    recovered_at: str | None = None
    recovery_duration_ms: float | None = None
    affected_tasks: list[str] = field(default_factory=list)
    replacement_agent_id: str | None = None
    winning_bid_score: float | None = None
    lease_validated: bool = False
    bids_submitted: bool = False
    reassigned: bool = False


class FaultDetector:
    """
    Monitors peer heartbeats without declaring permanent failure on a single missed heartbeat.
    Escalates through:
      1 missed heartbeat -> DEGRADED / warning
      2+ missed heartbeats (>= 3.2s) -> SUSPECTED_FAILURE + lease verification
      Lease invalidation/expiry -> Decentralized re-bidding + task ownership update
      >= 7.5s silent -> Confirmed FAILED
    """

    def __init__(self) -> None:
        self.incident = FaultIncidentState()
        self.recovery_history: list[FaultRecoveryMetric] = []
        self._event_seq = 0
        self._warned_first_miss: set[str] = set()
        self._suspected_agents: set[str] = set()
        self._confirmed_failed: set[str] = set()

    def reset(self) -> None:
        self.incident = FaultIncidentState()
        self.recovery_history.clear()
        self._event_seq = 0
        self._warned_first_miss.clear()
        self._suspected_agents.clear()
        self._confirmed_failed.clear()

    def inject_link_drop(
        self,
        agent: DroneAgent,
        sim_time_s: float,
        tasks: list[TaskRecord],
        log_fn,
    ) -> None:
        agent.link_dropped = True
        agent.speed_mps = 0.0
        agent.current_phase = "Heartbeat Interrupted (Fault Injected)"
        affected = [
            t.task_id
            for t in tasks
            if t.owner_id == agent.agent_id and t.status != TaskStatus.COMPLETED
        ]
        self.incident = FaultIncidentState(
            active=True,
            target_agent_id=agent.agent_id,
            stage="HEARTBEAT_INTERRUPTED",
            failure_injected_sim_t=sim_time_s,
            affected_tasks=affected,
        )
        log_fn(
            category="FAULTS",
            event_type=ActivityEventType.SIMULATION_STATE,
            severity="warning",
            agent_id=agent.agent_id,
            task_id=affected[0] if affected else None,
            message=(
                f"Fault injected on {agent.agent_id}: heartbeat transmission stopped; "
                f"peer monitors awaiting timeout verification."
            ),
        )

    def restore_agent(
        self,
        agent: DroneAgent,
        sim_time_s: float,
        bus: CommunicationBus,
        log_fn,
    ) -> None:
        was_faulted = (
            agent.link_dropped
            or agent.status in (AgentStatus.SUSPECTED_FAILURE, AgentStatus.FAILED)
        )
        agent.link_dropped = False
        agent.missed_heartbeats = 0
        agent.status = AgentStatus.RECOVERING
        agent.comm_status = CommStatus.SYNCING
        agent.current_phase = "Restoring link & syncing task versions"
        agent.emit_heartbeat(sim_time_s, bus)
        self._warned_first_miss.discard(agent.agent_id)
        self._suspected_agents.discard(agent.agent_id)
        self._confirmed_failed.discard(agent.agent_id)

        if self.incident.target_agent_id == agent.agent_id:
            self.incident.active = False
            self.incident.stage = "AGENT_RESTORED"

        if was_faulted:
            log_fn(
                category="SYSTEM",
                event_type=ActivityEventType.AGENT_RESTORED,
                severity="success",
                agent_id=agent.agent_id,
                message=(
                    f"{agent.agent_id} connection restored; synced latest EFADTO task versions "
                    f"from peers without overriding higher-version leases."
                ),
            )

    def evaluate_peers(
        self,
        agents: list[DroneAgent],
        tasks: list[TaskRecord],
        sim_time_s: float,
        bus: CommunicationBus,
        log_fn,
    ) -> None:
        for agent in agents:
            if not agent.link_dropped:
                continue

            age = max(0.0, sim_time_s - agent.last_heartbeat_sim_t)

            # Stage 1: Single missed heartbeat -> warning only, NOT permanent failure
            if age >= FIRST_MISS_THRESHOLD_S and agent.agent_id not in self._warned_first_miss:
                self._warned_first_miss.add(agent.agent_id)
                agent.missed_heartbeats = 1
                agent.comm_status = CommStatus.DEGRADED
                if self.incident.target_agent_id == agent.agent_id:
                    self.incident.stage = "FIRST_HEARTBEAT_MISSED"
                log_fn(
                    category="FAULTS",
                    event_type=ActivityEventType.HEARTBEAT_MISSED,
                    severity="warning",
                    agent_id=agent.agent_id,
                    message=(
                        f"{agent.agent_id} missed 1 heartbeat ({age:.1f}s); monitoring peer link "
                        f"before declaring failure (anti-false-positive guard)."
                    ),
                )

            # Stage 2: Timeout reached -> SUSPECTED_FAILURE + validate leases
            if age >= SUSPECTED_FAILURE_THRESHOLD_S and agent.agent_id not in self._suspected_agents:
                self._suspected_agents.add(agent.agent_id)
                agent.missed_heartbeats = 2
                agent.status = AgentStatus.SUSPECTED_FAILURE
                agent.comm_status = CommStatus.TIMEOUT
                agent.current_phase = "SUSPECTED FAILURE (Heartbeat Timeout)"

                if self.incident.target_agent_id == agent.agent_id:
                    self.incident.stage = "SUSPECTED_FAILURE"
                    self.incident.suspected_sim_t = sim_time_s
                    self.incident.suspected_at = utc_now_iso()

                bus.emit(
                    msg_type=MessageType.FAULT_NOTIFICATION,
                    sender_id="PEER-WATCHDOG",
                    sim_time_s=sim_time_s,
                    recipient_id="BROADCAST",
                    payload={"suspected_agent": agent.agent_id, "heartbeat_age_s": round(age, 2)},
                )

                log_fn(
                    category="FAULTS",
                    event_type=ActivityEventType.HEARTBEAT_TIMEOUT,
                    severity="error",
                    agent_id=agent.agent_id,
                    message=f"Heartbeat timeout for {agent.agent_id} after {age:.1f}s silence.",
                )
                log_fn(
                    category="FAULTS",
                    event_type=ActivityEventType.AGENT_SUSPECTED_FAILURE,
                    severity="error",
                    agent_id=agent.agent_id,
                    message=(
                        f"{agent.agent_id} marked SUSPECTED_FAILURE by peer watchdogs; "
                        f"checking task ownership & lease validity."
                    ),
                )

                # Check unfinished tasks owned by suspected agent: wait for lease expiry or invalidate stale lease
                for task in tasks:
                    if task.owner_id == agent.agent_id and task.status != TaskStatus.COMPLETED:
                        # If lease already expired or within short grace window, mark ownership invalid
                        # In our EFADTO demo, once SUSPECTED_FAILURE is confirmed across peers,
                        # suspected owner's lease is contested/invalidated on next lease check or expiry.
                        if task.lease_expires_at is None or (task.lease_expires_at - sim_time_s) <= 1.2:
                            task.lease_expires_at = sim_time_s
                            task.lease_remaining_s = 0.0
                        else:
                            # Shorten remaining contested lease window to 1.0s so lease expiration is clearly visible
                            task.lease_expires_at = min(task.lease_expires_at, sim_time_s + 1.0)
                        if self.incident.target_agent_id == agent.agent_id:
                            self.incident.lease_validated = True

            # Stage 3: Confirmed permanent failure if silence persists
            if age >= CONFIRMED_FAILURE_THRESHOLD_S and agent.agent_id not in self._confirmed_failed:
                self._confirmed_failed.add(agent.agent_id)
                agent.missed_heartbeats = max(agent.missed_heartbeats, 5)
                agent.status = AgentStatus.FAILED
                agent.comm_status = CommStatus.DISCONNECTED
                agent.current_phase = "FAILED (Confirmed Unreachable)"
                if self.incident.target_agent_id == agent.agent_id:
                    self.incident.confirmed_at = utc_now_iso()
                    if not self.incident.reassigned:
                        self.incident.stage = "CONFIRMED_FAILED"

                log_fn(
                    category="FAULTS",
                    event_type=ActivityEventType.AGENT_FAILED,
                    severity="error",
                    agent_id=agent.agent_id,
                    message=(
                        f"{agent.agent_id} confirmed FAILED after {age:.1f}s without heartbeat recovery."
                    ),
                )

    def record_reassignment(
        self,
        task_id: str,
        replacement_agent_id: str,
        bid_score: float,
        sim_time_s: float,
    ) -> None:
        if not self.incident.target_agent_id:
            return
        if task_id not in self.incident.affected_tasks and self.incident.affected_tasks:
            return

        self.incident.lease_validated = True
        self.incident.bids_submitted = True
        self.incident.reassigned = True
        self.incident.replacement_agent_id = replacement_agent_id
        self.incident.winning_bid_score = bid_score
        self.incident.stage = "TASK_REASSIGNED"
        self.incident.recovered_at = utc_now_iso()

        injected_t = self.incident.failure_injected_sim_t or sim_time_s
        suspected_t = self.incident.suspected_sim_t or sim_time_s
        detection_ms = round(max(400.0, (suspected_t - injected_t) * 1000.0), 0)
        reassignment_ms = round(max(120.0, (sim_time_s - suspected_t) * 1000.0), 0)
        total_ms = round(detection_ms + reassignment_ms, 0)
        self.incident.recovery_duration_ms = total_ms

        self._event_seq += 1
        self.recovery_history.append(
            FaultRecoveryMetric(
                event_id=f"REC-{self._event_seq:03d}",
                failed_agent_id=self.incident.target_agent_id,
                replacement_agent_id=replacement_agent_id,
                task_id=task_id,
                detection_ms=detection_ms,
                reassignment_ms=reassignment_ms,
                total_recovery_ms=total_ms,
                timestamp=utc_now_iso(),
            )
        )
        if len(self.recovery_history) > 20:
            self.recovery_history = self.recovery_history[-20:]

    def snapshot(self, agents_by_id: dict[str, DroneAgent], sim_time_s: float) -> FaultRecoverySnapshot:
        target = self.incident.target_agent_id
        agent = agents_by_id.get(target) if target else None
        missed = agent.missed_heartbeats if agent else 0
        hb_age = round(max(0.0, sim_time_s - agent.last_heartbeat_sim_t), 2) if agent else 0.0

        has_target = target is not None
        suspected_done = self.incident.suspected_at is not None
        lease_done = self.incident.lease_validated or (
            suspected_done and bool(self.incident.affected_tasks) and self.incident.reassigned
        )
        bids_done = self.incident.bids_submitted
        reassigned_done = self.incident.reassigned

        steps = [
            FaultRecoveryStep(
                step=1,
                key="hb_stop",
                label="Heartbeat Interrupted",
                status="done" if has_target else "pending",
                detail=(
                    f"{target} stopped sending heartbeats ({missed} missed)"
                    if has_target
                    else "Awaiting fault injection"
                ),
            ),
            FaultRecoveryStep(
                step=2,
                key="suspected",
                label="Timeout -> SUSPECTED_FAILURE",
                status="done" if suspected_done else ("active" if has_target else "pending"),
                detail=(
                    f"Peer watchdog flagged SUSPECTED_FAILURE ({hb_age:.1f}s silent)"
                    if suspected_done
                    else (
                        f"Evaluating heartbeat timeout ({hb_age:.1f}s / {SUSPECTED_FAILURE_THRESHOLD_S:.1f}s)"
                        if has_target
                        else "Not triggered on 1st missed heartbeat"
                    )
                ),
            ),
            FaultRecoveryStep(
                step=3,
                key="lease_check",
                label="Ownership & Lease Validation",
                status="done" if lease_done else ("active" if suspected_done else "pending"),
                detail=(
                    f"Invalidated unfinished task lease ({', '.join(self.incident.affected_tasks)})"
                    if lease_done and self.incident.affected_tasks
                    else (
                        "Suspected agent held no active task"
                        if suspected_done and not self.incident.affected_tasks
                        else "Checks task version & lease expiration"
                    )
                ),
            ),
            FaultRecoveryStep(
                step=4,
                key="bidding",
                label="Eligible Peer Bidding",
                status="done" if bids_done else ("active" if lease_done and self.incident.affected_tasks else "pending"),
                detail=(
                    f"Healthy peers bid on {', '.join(self.incident.affected_tasks)}"
                    if bids_done
                    else "Battery, distance & workload scoring"
                ),
            ),
            FaultRecoveryStep(
                step=5,
                key="reassign",
                label="Ownership Updated & Reassigned",
                status="done" if reassigned_done else ("active" if bids_done else "pending"),
                detail=(
                    f"Awarded to {self.incident.replacement_agent_id} (score {self.incident.winning_bid_score:.1f}) in {self.incident.recovery_duration_ms:.0f} ms"
                    if reassigned_done and self.incident.replacement_agent_id
                    else "Version incremented; logged to Activity Log"
                ),
            ),
        ]

        return FaultRecoverySnapshot(
            active=self.incident.active,
            target_agent_id=target,
            stage=self.incident.stage,
            missed_heartbeats=missed,
            heartbeat_age_s=hb_age,
            suspected_at=self.incident.suspected_at,
            confirmed_at=self.incident.confirmed_at,
            recovered_at=self.incident.recovered_at,
            recovery_duration_ms=self.incident.recovery_duration_ms,
            affected_tasks=list(self.incident.affected_tasks),
            replacement_agent_id=self.incident.replacement_agent_id,
            winning_bid_score=self.incident.winning_bid_score,
            steps=steps,
        )
