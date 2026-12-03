"""Event-triggered peer communication bus and periodic baseline comparison model."""

from __future__ import annotations

from dataclasses import dataclass, field
from .models import CommSeriesPoint, CommStats, MessageType


@dataclass
class CommunicationMessage:
    msg_id: str
    msg_type: MessageType
    sender_id: str
    recipient_id: str  # "BROADCAST" or specific agent ID
    sim_time_s: float
    payload: dict


@dataclass
class CommunicationBus:
    """
    Tracks genuine event-triggered decentralized agent messages and computes a
    transparent simulated periodic-update baseline for bandwidth comparison.
    """

    periodic_rate_hz: float = 2.0  # Baseline: 2 Hz central polling/broadcast per agent + controller acks
    total_messages: int = 0
    heartbeat_messages: int = 0
    task_allocation_messages: int = 0
    fault_notifications: int = 0
    reassignment_messages: int = 0
    periodic_baseline_messages: float = 0.0
    history: list[CommSeriesPoint] = field(default_factory=list)
    recent_messages: list[CommunicationMessage] = field(default_factory=list)
    _msg_counter: int = 0
    _last_sample_t: float = -1.0
    _prev_event_total: int = 0
    _prev_periodic_total: float = 0.0

    def reset(self) -> None:
        self.total_messages = 0
        self.heartbeat_messages = 0
        self.task_allocation_messages = 0
        self.fault_notifications = 0
        self.reassignment_messages = 0
        self.periodic_baseline_messages = 0.0
        self.history.clear()
        self.recent_messages.clear()
        self._msg_counter = 0
        self._last_sample_t = -1.0
        self._prev_event_total = 0
        self._prev_periodic_total = 0.0

    def emit(
        self,
        msg_type: MessageType,
        sender_id: str,
        sim_time_s: float,
        recipient_id: str = "BROADCAST",
        payload: dict | None = None,
    ) -> CommunicationMessage:
        self._msg_counter += 1
        self.total_messages += 1

        if msg_type == MessageType.HEARTBEAT:
            self.heartbeat_messages += 1
        elif msg_type in (
            MessageType.TASK_ANNOUNCEMENT,
            MessageType.TASK_BID,
            MessageType.OWNERSHIP_CLAIM,
            MessageType.LEASE_RENEWAL,
        ):
            self.task_allocation_messages += 1
        elif msg_type == MessageType.FAULT_NOTIFICATION:
            self.fault_notifications += 1
        elif msg_type == MessageType.REASSIGNMENT:
            self.reassignment_messages += 1

        msg = CommunicationMessage(
            msg_id=f"MSG-{self._msg_counter:05d}",
            msg_type=msg_type,
            sender_id=sender_id,
            recipient_id=recipient_id,
            sim_time_s=round(sim_time_s, 2),
            payload=payload or {},
        )
        self.recent_messages.append(msg)
        if len(self.recent_messages) > 120:
            self.recent_messages = self.recent_messages[-120:]
        return msg

    def advance_periodic_baseline(self, dt_s: float, active_agent_count: int) -> None:
        """
        Simulated baseline model:
        In a traditional centralized periodic architecture, each agent broadcasts full state
        at `periodic_rate_hz` AND receives central coordinator polling/task sync frames.
        For 3 drones at 2 Hz with state + task-sync pairs, baseline rate = ~12 msgs/sec when active
        (3 agents * 2 Hz * 2 frames: telemetry push + central heartbeat/command poll).
        """
        effective_agents = max(1, active_agent_count)
        baseline_rate_per_sec = effective_agents * self.periodic_rate_hz * 2.0
        self.periodic_baseline_messages += baseline_rate_per_sec * dt_s

    def record_sample(self, sim_time_s: float) -> None:
        if self._last_sample_t >= 0 and (sim_time_s - self._last_sample_t) < 1.0:
            return
        dt = max(1.0, sim_time_s - self._last_sample_t) if self._last_sample_t >= 0 else 1.0
        event_rate = (self.total_messages - self._prev_event_total) / dt
        periodic_rate = (self.periodic_baseline_messages - self._prev_periodic_total) / dt

        self._prev_event_total = self.total_messages
        self._prev_periodic_total = self.periodic_baseline_messages
        self._last_sample_t = sim_time_s

        mins = int(sim_time_s // 60)
        secs = int(sim_time_s % 60)
        point = CommSeriesPoint(
            t_sec=round(sim_time_s, 1),
            time_label=f"{mins:02d}:{secs:02d}",
            event_triggered_cumulative=self.total_messages,
            periodic_baseline_cumulative=int(round(self.periodic_baseline_messages)),
            event_rate_msg_s=round(max(0.0, event_rate), 2),
            periodic_rate_msg_s=round(max(0.0, periodic_rate), 2),
            heartbeats=self.heartbeat_messages,
            allocations=self.task_allocation_messages,
            faults=self.fault_notifications,
            reassignments=self.reassignment_messages,
        )
        self.history.append(point)
        if len(self.history) > 90:
            self.history = self.history[-90:]

    def stats(self) -> CommStats:
        periodic_int = int(round(self.periodic_baseline_messages))
        if periodic_int > 0:
            saving = max(0.0, min(99.9, (1.0 - (self.total_messages / periodic_int)) * 100.0))
        else:
            saving = 0.0
        return CommStats(
            total_messages=self.total_messages,
            heartbeat_messages=self.heartbeat_messages,
            task_allocation_messages=self.task_allocation_messages,
            fault_notifications=self.fault_notifications,
            reassignment_messages=self.reassignment_messages,
            periodic_baseline_messages=periodic_int,
            bandwidth_saving_pct=round(saving, 1),
            periodic_baseline_rate_hz=self.periodic_rate_hz,
            comm_mode_label="EVENT-TRIGGERED EFADTO MESH (Simulated)",
        )
