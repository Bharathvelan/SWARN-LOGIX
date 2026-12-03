"""EFADTO: Event-Triggered Fault-Aware Distributed Task Ownership protocol."""

from __future__ import annotations

from dataclasses import dataclass, field
from .agents import DroneAgent
from .communication import CommunicationBus
from .models import (
    ActivityEventType,
    MessageType,
    OwnershipStatus,
    TaskBid,
    TaskPriority,
    TaskRecord,
    TaskStatus,
)
from .tasks import utc_now_iso


PRIORITY_ORDER = {
    TaskPriority.CRITICAL: 0,
    TaskPriority.HIGH: 1,
    TaskPriority.NORMAL: 2,
    TaskPriority.LOW: 3,
}


@dataclass
class EFADTOProtocol:
    """
    Implements decentralized bidding, battery-aware eligibility checks,
    versioned task records, lease expiration checks, and autonomous ownership claims.
    No central assignment authority is used: agents submit bids independently and
    deterministic consensus selects the valid owner.
    """

    round_counter: int = 0
    recent_bids: list[TaskBid] = field(default_factory=list)
    _task_start_sim_t: dict[str, float] = field(default_factory=dict)

    def reset(self) -> None:
        self.round_counter = 0
        self.recent_bids.clear()
        self._task_start_sim_t.clear()

    def check_lease_expirations(
        self,
        tasks: list[TaskRecord],
        agents_by_id: dict[str, DroneAgent],
        sim_time_s: float,
        bus: CommunicationBus,
        log_fn,
    ) -> list[TaskRecord]:
        """Update lease countdowns and release unfinished tasks whose leases expired."""
        expired_tasks: list[TaskRecord] = []

        for task in tasks:
            if task.status == TaskStatus.COMPLETED:
                task.lease_remaining_s = 0.0
                continue

            if task.owner_id and task.lease_expires_at is not None:
                remaining = max(0.0, task.lease_expires_at - sim_time_s)
                task.lease_remaining_s = round(remaining, 2)

                if remaining <= 0.0 and task.ownership_status == OwnershipStatus.VERIFIED:
                    previous_owner = task.owner_id
                    task.ownership_status = OwnershipStatus.LEASE_EXPIRED
                    task.status = TaskStatus.REASSIGNING
                    task.owner_id = None
                    task.assigned_drone = None
                    task.lease_expires_at = None
                    task.lease_remaining_s = 0.0
                    expired_tasks.append(task)

                    if previous_owner in agents_by_id:
                        prev_agent = agents_by_id[previous_owner]
                        if prev_agent.current_task_id == task.task_id:
                            prev_agent.current_task_id = None
                        if task.task_id in prev_agent.queued_task_ids:
                            prev_agent.queued_task_ids.remove(task.task_id)

                    bus.emit(
                        msg_type=MessageType.FAULT_NOTIFICATION,
                        sender_id="PEER-CONSENSUS",
                        sim_time_s=sim_time_s,
                        recipient_id="BROADCAST",
                        payload={
                            "reason": "LEASE_EXPIRED",
                            "task_id": task.task_id,
                            "previous_owner": previous_owner,
                            "version": task.version,
                        },
                    )
                    log_fn(
                        category="EFADTO",
                        event_type=ActivityEventType.LEASE_EXPIRED,
                        severity="warning",
                        agent_id=previous_owner,
                        task_id=task.task_id,
                        message=(
                            f"Lease expired for {task.task_id} (v{task.version}) previously owned by "
                            f"{previous_owner}; unlocked for decentralized re-bidding."
                        ),
                    )
            else:
                task.lease_remaining_s = 0.0

        return expired_tasks

    def allocate_open_tasks(
        self,
        tasks: list[TaskRecord],
        agents: list[DroneAgent],
        sim_time_s: float,
        bus: CommunicationBus,
        log_fn,
    ) -> list[tuple[TaskRecord, TaskBid]]:
        """
        Event-triggered allocation for AVAILABLE or REASSIGNING tasks.
        Returns list of (task, winning_bid) pairs newly awarded in this cycle.
        """
        awarded: list[tuple[TaskRecord, TaskBid]] = []

        open_tasks = [
            t
            for t in tasks
            if t.status in (TaskStatus.AVAILABLE, TaskStatus.REASSIGNING)
            and t.owner_id is None
        ]
        # Highest priority first, then tasks awaiting reassignment
        open_tasks.sort(
            key=lambda t: (
                0 if t.status == TaskStatus.REASSIGNING else 1,
                PRIORITY_ORDER.get(t.priority, 9),
                t.task_id,
            )
        )

        for task in open_tasks:
            is_reassignment = task.status == TaskStatus.REASSIGNING
            max_allowed = 1 if is_reassignment else 0
            capable_agents = [
                a
                for a in agents
                if a.is_healthy_for_work()
                and ((1 if a.current_task_id is not None else 0) + len(a.queued_task_ids)) <= max_allowed
            ]
            if not capable_agents:
                continue

            task.status = TaskStatus.BIDDING
            self.round_counter += 1
            round_id = self.round_counter

            bus.emit(
                msg_type=MessageType.TASK_ANNOUNCEMENT,
                sender_id="DECENTRALIZED-QUEUE" if not is_reassignment else "PEER-RECOVERY",
                sim_time_s=sim_time_s,
                recipient_id="BROADCAST",
                payload={
                    "task_id": task.task_id,
                    "version": task.version,
                    "priority": task.priority.value,
                    "reassignment": is_reassignment,
                },
            )

            # Each drone independently evaluates and submits its bid
            round_bids: list[TaskBid] = []
            for agent in agents:
                workload = (1 if agent.current_task_id is not None else 0) + len(agent.queued_task_ids)
                bid = agent.evaluate_bid(
                    task=task,
                    active_workload=workload,
                    round_id=round_id,
                    allow_queued=is_reassignment,
                )
                round_bids.append(bid)

                if bid.eligible:
                    bus.emit(
                        msg_type=MessageType.TASK_BID,
                        sender_id=agent.agent_id,
                        sim_time_s=sim_time_s,
                        recipient_id="BROADCAST",
                        payload={
                            "task_id": task.task_id,
                            "score": bid.score,
                            "battery_pct": bid.battery_pct,
                            "distance_m": bid.distance_m,
                        },
                    )
                    log_fn(
                        category="EFADTO",
                        event_type=ActivityEventType.TASK_BID_SUBMITTED,
                        severity="info",
                        agent_id=agent.agent_id,
                        task_id=task.task_id,
                        message=(
                            f"{agent.agent_id} submitted bid score {bid.score:.1f} for {task.task_id} "
                            f"(Batt {bid.battery_pct:.0f}%, Dist {bid.distance_m:.0f}m)"
                        ),
                        details={"score": bid.score, "round_id": round_id},
                    )

            task.recent_bids = round_bids
            self.recent_bids = (round_bids + self.recent_bids)[:30]

            eligible_bids = [b for b in round_bids if b.eligible]
            if not eligible_bids:
                task.status = TaskStatus.REASSIGNING if is_reassignment else TaskStatus.AVAILABLE
                continue

            # Deterministic distributed consensus on highest bid
            eligible_bids.sort(
                key=lambda b: (-b.score, -b.battery_pct, b.workload, b.agent_id)
            )
            winner_bid = eligible_bids[0]
            winner_agent = next(a for a in agents if a.agent_id == winner_bid.agent_id)

            # Versioned record increment & lease creation
            task.version += 1
            task.owner_id = winner_agent.agent_id
            task.assigned_drone = winner_agent.agent_id
            task.ownership_status = OwnershipStatus.VERIFIED
            task.lease_expires_at = sim_time_s + task.lease_ttl_s
            task.lease_remaining_s = task.lease_ttl_s
            task.status = TaskStatus.ASSIGNED
            if task.assigned_at is None:
                task.assigned_at = utc_now_iso()
                self._task_start_sim_t[task.task_id] = sim_time_s
            if is_reassignment:
                task.reassignment_count += 1

            winner_agent.assign_task_locally(task)

            bus.emit(
                msg_type=MessageType.OWNERSHIP_CLAIM,
                sender_id=winner_agent.agent_id,
                sim_time_s=sim_time_s,
                recipient_id="BROADCAST",
                payload={
                    "task_id": task.task_id,
                    "version": task.version,
                    "lease_ttl_s": task.lease_ttl_s,
                },
            )

            if is_reassignment:
                bus.emit(
                    msg_type=MessageType.REASSIGNMENT,
                    sender_id=winner_agent.agent_id,
                    sim_time_s=sim_time_s,
                    recipient_id="BROADCAST",
                    payload={
                        "task_id": task.task_id,
                        "new_owner": winner_agent.agent_id,
                        "version": task.version,
                        "bid_score": winner_bid.score,
                    },
                )
                log_fn(
                    category="FAULTS",
                    event_type=ActivityEventType.TASK_REASSIGNED,
                    severity="success",
                    agent_id=winner_agent.agent_id,
                    task_id=task.task_id,
                    message=(
                        f"Task {task.task_id} ownership reassigned to {winner_agent.agent_id} "
                        f"(v{task.version}, bid {winner_bid.score:.1f})."
                    ),
                    details={"version": task.version, "score": winner_bid.score},
                )
            else:
                log_fn(
                    category="EFADTO",
                    event_type=ActivityEventType.TASK_OWNERSHIP_AWARDED,
                    severity="success",
                    agent_id=winner_agent.agent_id,
                    task_id=task.task_id,
                    message=(
                        f"Ownership of {task.task_id} awarded to {winner_agent.agent_id} "
                        f"(v{task.version}, lease {task.lease_ttl_s:.1f}s, score {winner_bid.score:.1f})."
                    ),
                    details={"version": task.version, "score": winner_bid.score},
                )

            awarded.append((task, winner_bid))

        return awarded

    def get_task_start_sim_time(self, task_id: str, fallback: float) -> float:
        return self._task_start_sim_t.get(task_id, fallback)
