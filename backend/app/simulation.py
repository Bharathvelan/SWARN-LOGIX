"""Simulation engine coordinating autonomous agents, EFADTO protocol, and telemetry."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from .agents import DroneAgent, LOW_BATTERY_WARNING_PCT
from .communication import CommunicationBus
from .efadto import EFADTOProtocol
from .fault_detection import FaultDetector
from .models import (
    ActivityEventType,
    ActivityLogEntry,
    AgentStatus,
    AgentUtilizationPoint,
    AnalyticsSnapshot,
    BatteryHistoryPoint,
    CompletionHistoryPoint,
    MissionState,
    OverviewMetrics,
    SimulationSnapshot,
    TaskExecutionMetric,
    TaskPriority,
    TaskRecord,
    TaskStatus,
)
from .sample_data import ALL_WAYPOINTS, INITIAL_AGENT_SPECS, waypoint_by_id
from .tasks import TaskFactory, utc_now_iso


TICK_INTERVAL_S = 0.25


class SimulationEngine:
    """
    Simulation harness hosting three autonomous DroneAgent instances, the event-triggered
    CommunicationBus, EFADTOProtocol mechanics, and FaultDetector.
    Acts strictly as the environment simulator and telemetry publisher — NOT as a central
    task assignment authority.
    """

    def __init__(self) -> None:
        self._lock: asyncio.Lock | None = None
        self._lock_loop: asyncio.AbstractEventLoop | None = None
        self.bus = CommunicationBus()
        self.efadto = EFADTOProtocol()
        self.fault_detector = FaultDetector()
        self.task_factory = TaskFactory(seed=42)

        self.agents: list[DroneAgent] = []
        self.agents_by_id: dict[str, DroneAgent] = {}
        self.tasks: list[TaskRecord] = []
        self.tasks_by_id: dict[str, TaskRecord] = {}
        self.activity_log: list[ActivityLogEntry] = []

        self.battery_history: list[BatteryHistoryPoint] = []
        self.completion_history: list[CompletionHistoryPoint] = []
        self.task_execution_history: list[TaskExecutionMetric] = []

        self.sim_running: bool = True
        self.sim_paused: bool = False
        self.sim_time_s: float = 0.0
        self.sim_speed: float = 1.0

        self._log_seq: int = 0
        self._last_analytics_sample_t: float = -1.0
        self._subscribers: set[asyncio.Queue[dict]] = set()

        self._initialize_world(auto_allocate=True)

    def _get_lock(self) -> asyncio.Lock:
        loop = asyncio.get_running_loop()
        if self._lock is None or self._lock_loop is not loop:
            self._lock = asyncio.Lock()
            self._lock_loop = loop
        return self._lock

    def _initialize_world(self, auto_allocate: bool = True) -> None:
        self.bus.reset()
        self.efadto.reset()
        self.fault_detector.reset()
        self.task_factory.reset(seed=42)

        self.agents = []
        self.agents_by_id = {}
        self.tasks = []
        self.tasks_by_id = {}
        self.activity_log = []
        self.battery_history = []
        self.completion_history = []
        self.task_execution_history = []

        self.sim_time_s = 0.0
        self._log_seq = 0
        self._last_analytics_sample_t = -1.0

        for spec in INITIAL_AGENT_SPECS:
            depot = waypoint_by_id(spec["depot_id"])
            agent = DroneAgent(
                agent_id=spec["agent_id"],
                callsign=spec["callsign"],
                home_position=depot.position,
                cruise_altitude_m=spec["cruise_altitude_m"],
                battery_pct=spec["battery_pct"],
            )
            self.agents.append(agent)
            self.agents_by_id[agent.agent_id] = agent
            agent.emit_heartbeat(self.sim_time_s, self.bus)
            self._log(
                category="SYSTEM",
                event_type=ActivityEventType.AGENT_CONNECTED,
                severity="success",
                agent_id=agent.agent_id,
                message=(
                    f"{agent.agent_id} online at {depot.id} ({depot.name}); "
                    f"battery {agent.battery_pct:.0f}%, EFADTO peer node ready."
                ),
            )

        seeded = self.task_factory.create_seeded_tasks()
        for task in seeded:
            self.tasks.append(task)
            self.tasks_by_id[task.task_id] = task
            self._log(
                category="MISSIONS",
                event_type=ActivityEventType.TASK_CREATED,
                severity="info",
                task_id=task.task_id,
                message=(
                    f"Task {task.task_id} [{task.priority.value}] created: {task.title} "
                    f"({task.pickup_zone.split(' ')[0]} -> {task.dropoff_zone.split(' ')[0]}, "
                    f"{task.distance_m:.0f}m, est. {task.estimated_energy_pct:.1f}% batt)."
                ),
            )

        if auto_allocate:
            self.efadto.allocate_open_tasks(
                tasks=self.tasks,
                agents=self.agents,
                sim_time_s=self.sim_time_s,
                bus=self.bus,
                log_fn=self._log,
            )

        self.bus.record_sample(self.sim_time_s)
        self._record_analytics_sample()

    def _log(
        self,
        category: str,
        event_type: ActivityEventType,
        severity: str,
        message: str,
        agent_id: str | None = None,
        task_id: str | None = None,
        details: dict | None = None,
    ) -> None:
        self._log_seq += 1
        entry = ActivityLogEntry(
            id=f"EVT-{self._log_seq:05d}",
            timestamp=utc_now_iso(),
            sim_time_s=round(self.sim_time_s, 1),
            category=category,  # type: ignore[arg-type]
            event_type=event_type,
            severity=severity,  # type: ignore[arg-type]
            agent_id=agent_id,
            task_id=task_id,
            message=message,
            details=details or {},
        )
        self.activity_log.insert(0, entry)
        if len(self.activity_log) > 160:
            self.activity_log = self.activity_log[:160]

    def _record_analytics_sample(self) -> None:
        if self._last_analytics_sample_t >= 0 and (self.sim_time_s - self._last_analytics_sample_t) < 1.0:
            return
        self._last_analytics_sample_t = self.sim_time_s

        mins = int(self.sim_time_s // 60)
        secs = int(self.sim_time_s % 60)
        label = f"{mins:02d}:{secs:02d}"

        by_id = self.agents_by_id
        self.battery_history.append(
            BatteryHistoryPoint(
                t_sec=round(self.sim_time_s, 1),
                time_label=label,
                drone_a=round(by_id["DRONE-A"].battery_pct, 1),
                drone_b=round(by_id["DRONE-B"].battery_pct, 1),
                drone_c=round(by_id["DRONE-C"].battery_pct, 1),
            )
        )
        if len(self.battery_history) > 90:
            self.battery_history = self.battery_history[-90:]

        completed = sum(1 for t in self.tasks if t.status == TaskStatus.COMPLETED)
        in_prog = sum(
            1
            for t in self.tasks
            if t.status in (TaskStatus.ASSIGNED, TaskStatus.IN_PROGRESS, TaskStatus.BIDDING)
        )
        pending = sum(
            1 for t in self.tasks if t.status in (TaskStatus.AVAILABLE, TaskStatus.REASSIGNING)
        )
        self.completion_history.append(
            CompletionHistoryPoint(
                t_sec=round(self.sim_time_s, 1),
                time_label=label,
                completed=completed,
                pending=pending,
                in_progress=in_prog,
                total=len(self.tasks),
            )
        )
        if len(self.completion_history) > 90:
            self.completion_history = self.completion_history[-90:]

    async def step_once(self) -> None:
        async with self._get_lock():
            if not self.sim_running or self.sim_paused:
                return

            dt_s = TICK_INTERVAL_S * self.sim_speed
            self.sim_time_s += dt_s

            healthy_or_active_count = sum(
                1 for a in self.agents if not a.link_dropped
            )
            self.bus.advance_periodic_baseline(dt_s, healthy_or_active_count)

            # 1. Peer watchdog evaluates heartbeat timeouts and suspected failures
            self.fault_detector.evaluate_peers(
                agents=self.agents,
                tasks=self.tasks,
                sim_time_s=self.sim_time_s,
                bus=self.bus,
                log_fn=self._log,
            )

            # 2. Check lease expirations on active versioned tasks
            self.efadto.check_lease_expirations(
                tasks=self.tasks,
                agents_by_id=self.agents_by_id,
                sim_time_s=self.sim_time_s,
                bus=self.bus,
                log_fn=self._log,
            )

            # 3. Step autonomous drone physics, energy, and event-triggered heartbeats
            for agent in self.agents:
                events = agent.step(
                    dt_s=dt_s,
                    sim_time_s=self.sim_time_s,
                    tasks_by_id=self.tasks_by_id,
                    bus=self.bus,
                )
                completed_task: TaskRecord | None = events.get("completed_task")
                if completed_task is not None:
                    start_t = self.efadto.get_task_start_sim_time(
                        completed_task.task_id, self.sim_time_s
                    )
                    exec_s = round(max(1.0, self.sim_time_s - start_t), 1)
                    completed_task.execution_time_s = exec_s
                    self.task_execution_history.append(
                        TaskExecutionMetric(
                            task_id=completed_task.task_id,
                            drone_id=agent.agent_id,
                            duration_s=exec_s,
                            energy_wh=completed_task.estimated_energy_wh,
                            priority=completed_task.priority.value,
                            reassigned=completed_task.reassignment_count > 0,
                        )
                    )
                    self._log(
                        category="MISSIONS",
                        event_type=ActivityEventType.MISSION_COMPLETED,
                        severity="success",
                        agent_id=agent.agent_id,
                        task_id=completed_task.task_id,
                        message=(
                            f"{agent.agent_id} completed {completed_task.task_id} ({completed_task.title}) "
                            f"in {exec_s:.1f}s at {completed_task.dropoff_zone.split(' ')[0]}."
                        ),
                    )
                if events.get("low_battery") or (
                    agent.battery_pct < LOW_BATTERY_WARNING_PCT and agent.low_battery_alert_emitted
                    and not any(
                        e.event_type == ActivityEventType.LOW_BATTERY_WARNING
                        and e.agent_id == agent.agent_id
                        for e in self.activity_log[:12]
                    )
                ):
                    if agent.battery_pct < LOW_BATTERY_WARNING_PCT:
                        self._log(
                            category="SYSTEM",
                            event_type=ActivityEventType.LOW_BATTERY_WARNING,
                            severity="warning",
                            agent_id=agent.agent_id,
                            message=(
                                f"Low battery warning on {agent.agent_id} ({agent.battery_pct:.1f}%): "
                                f"battery-aware eligibility restricted."
                            ),
                        )

            # 4. Run decentralized EFADTO bidding for open or reassigned tasks
            awarded = self.efadto.allocate_open_tasks(
                tasks=self.tasks,
                agents=self.agents,
                sim_time_s=self.sim_time_s,
                bus=self.bus,
                log_fn=self._log,
            )
            for task, winner_bid in awarded:
                if task.reassignment_count > 0:
                    self.fault_detector.record_reassignment(
                        task_id=task.task_id,
                        replacement_agent_id=winner_bid.agent_id,
                        bid_score=winner_bid.score,
                        sim_time_s=self.sim_time_s,
                    )

            # 5. Record 1-second resolution series for communication and analytics
            self.bus.record_sample(self.sim_time_s)
            self._record_analytics_sample()

            payload = self._build_snapshot().model_dump()

        await self._broadcast(payload)

    async def start_simulation(self) -> SimulationSnapshot:
        async with self._get_lock():
            self.sim_running = True
            self.sim_paused = False
            self._log(
                category="SYSTEM",
                event_type=ActivityEventType.SIMULATION_STATE,
                severity="info",
                message="Simulation started / resumed.",
            )
            snap = self._build_snapshot()
        await self._broadcast(snap.model_dump())
        return snap

    async def pause_simulation(self) -> SimulationSnapshot:
        async with self._get_lock():
            self.sim_paused = True
            self._log(
                category="SYSTEM",
                event_type=ActivityEventType.SIMULATION_STATE,
                severity="info",
                message="Simulation paused by operator.",
            )
            snap = self._build_snapshot()
        await self._broadcast(snap.model_dump())
        return snap

    async def reset_simulation(self) -> SimulationSnapshot:
        async with self._get_lock():
            self.sim_running = True
            self.sim_paused = False
            self._initialize_world(auto_allocate=True)
            self._log(
                category="SYSTEM",
                event_type=ActivityEventType.SIMULATION_STATE,
                severity="info",
                message="Simulation reset to initial 3-agent decentralized state.",
            )
            snap = self._build_snapshot()
        await self._broadcast(snap.model_dump())
        return snap

    async def set_speed(self, speed: float) -> SimulationSnapshot:
        async with self._get_lock():
            self.sim_speed = speed
            self._log(
                category="SYSTEM",
                event_type=ActivityEventType.SIMULATION_STATE,
                severity="info",
                message=f"Simulation time scale set to {speed:.1f}x.",
            )
            snap = self._build_snapshot()
        await self._broadcast(snap.model_dump())
        return snap

    async def generate_new_task(self, priority: TaskPriority | None = None) -> SimulationSnapshot:
        async with self._get_lock():
            task = self.task_factory.create_random_task(priority_override=priority)
            self.tasks.insert(0, task)
            self.tasks_by_id[task.task_id] = task
            self._log(
                category="MISSIONS",
                event_type=ActivityEventType.TASK_CREATED,
                severity="info",
                task_id=task.task_id,
                message=(
                    f"New task {task.task_id} [{task.priority.value}] injected: {task.title} "
                    f"({task.pickup_zone.split(' ')[0]} -> {task.dropoff_zone.split(' ')[0]})."
                ),
            )
            self.efadto.allocate_open_tasks(
                tasks=self.tasks,
                agents=self.agents,
                sim_time_s=self.sim_time_s,
                bus=self.bus,
                log_fn=self._log,
            )
            snap = self._build_snapshot()
        await self._broadcast(snap.model_dump())
        return snap

    async def simulate_drone_failure(self, agent_id: str | None = None) -> SimulationSnapshot:
        async with self._get_lock():
            candidates = [
                a
                for a in self.agents
                if not a.link_dropped
                and a.status not in (AgentStatus.SUSPECTED_FAILURE, AgentStatus.FAILED)
            ]
            if not candidates:
                self._log(
                    category="FAULTS",
                    event_type=ActivityEventType.SIMULATION_STATE,
                    severity="warning",
                    message="All drones are already in faulted/disconnected state.",
                )
                snap = self._build_snapshot()
            else:
                if agent_id and agent_id in self.agents_by_id:
                    target = self.agents_by_id[agent_id]
                    if target.link_dropped:
                        target = candidates[0]
                else:
                    # Prefer a healthy drone currently carrying a task to showcase live reassignment
                    executing = [a for a in candidates if a.current_task_id is not None]
                    target = executing[0] if executing else candidates[0]

                self.fault_detector.inject_link_drop(
                    agent=target,
                    sim_time_s=self.sim_time_s,
                    tasks=self.tasks,
                    log_fn=self._log,
                )
                snap = self._build_snapshot()
        await self._broadcast(snap.model_dump())
        return snap

    async def restore_drone_connection(self, agent_id: str | None = None) -> SimulationSnapshot:
        async with self._get_lock():
            if agent_id and agent_id in self.agents_by_id:
                targets = [self.agents_by_id[agent_id]]
            else:
                targets = [
                    a
                    for a in self.agents
                    if a.link_dropped
                    or a.status in (AgentStatus.SUSPECTED_FAILURE, AgentStatus.FAILED)
                ]

            if not targets:
                self._log(
                    category="SYSTEM",
                    event_type=ActivityEventType.SIMULATION_STATE,
                    severity="info",
                    message="All drone communication links are already healthy.",
                )
            else:
                for agent in targets:
                    self.fault_detector.restore_agent(
                        agent=agent,
                        sim_time_s=self.sim_time_s,
                        bus=self.bus,
                        log_fn=self._log,
                    )
                self.efadto.allocate_open_tasks(
                    tasks=self.tasks,
                    agents=self.agents,
                    sim_time_s=self.sim_time_s,
                    bus=self.bus,
                    log_fn=self._log,
                )
            snap = self._build_snapshot()
        await self._broadcast(snap.model_dump())
        return snap

    async def get_snapshot(self) -> SimulationSnapshot:
        async with self._get_lock():
            return self._build_snapshot()

    def _build_snapshot(self) -> SimulationSnapshot:
        total_agents = len(self.agents)
        suspected_agents = sum(
            1 for a in self.agents if a.status == AgentStatus.SUSPECTED_FAILURE
        )
        failed_agents = sum(1 for a in self.agents if a.status == AgentStatus.FAILED)
        active_agents = sum(
            1
            for a in self.agents
            if a.status not in (AgentStatus.SUSPECTED_FAILURE, AgentStatus.FAILED)
            and not a.link_dropped
        )

        available_tasks = sum(1 for t in self.tasks if t.status == TaskStatus.AVAILABLE)
        completed_tasks = sum(1 for t in self.tasks if t.status == TaskStatus.COMPLETED)
        in_progress_tasks = sum(
            1
            for t in self.tasks
            if t.status in (TaskStatus.ASSIGNED, TaskStatus.IN_PROGRESS, TaskStatus.BIDDING)
        )
        pending_tasks = sum(
            1
            for t in self.tasks
            if t.status in (TaskStatus.AVAILABLE, TaskStatus.REASSIGNING)
        )

        if failed_agents + suspected_agents == total_agents:
            network_status = "MESH OFFLINE"
        elif failed_agents + suspected_agents > 0 or any(a.link_dropped for a in self.agents):
            lost = sum(1 for a in self.agents if a.link_dropped or a.status in (AgentStatus.SUSPECTED_FAILURE, AgentStatus.FAILED))
            network_status = f"DEGRADED ({lost} LINK{'S' if lost > 1 else ''} LOST)"
        else:
            network_status = "MESH NOMINAL (P2P)"

        if self.sim_paused:
            mission_status = MissionState.PAUSED
        elif not self.sim_running:
            mission_status = MissionState.STANDBY
        elif suspected_agents > 0 or failed_agents > 0 or any(
            t.status == TaskStatus.REASSIGNING for t in self.tasks
        ):
            mission_status = MissionState.DEGRADED_RECOVERY
        elif self.tasks and completed_tasks == len(self.tasks):
            mission_status = MissionState.COMPLETED
        else:
            mission_status = MissionState.ACTIVE

        overview = OverviewMetrics(
            total_agents=total_agents,
            active_agents=active_agents,
            suspected_agents=suspected_agents,
            failed_agents=failed_agents,
            available_tasks=available_tasks,
            completed_tasks=completed_tasks,
            pending_tasks=pending_tasks,
            in_progress_tasks=in_progress_tasks,
            network_status=network_status,
            mission_status=mission_status,
            sim_running=self.sim_running,
            sim_paused=self.sim_paused,
            sim_time_s=round(self.sim_time_s, 1),
            sim_speed=self.sim_speed,
        )

        comm_stats = self.bus.stats()
        total_tasks = len(self.tasks)
        completion_rate = round((completed_tasks / total_tasks) * 100.0, 1) if total_tasks else 0.0
        rec_hist = self.fault_detector.recovery_history
        avg_recovery = (
            round(sum(r.total_recovery_ms for r in rec_hist) / len(rec_hist), 1)
            if rec_hist
            else 0.0
        )
        exec_hist = self.task_execution_history
        avg_exec = (
            round(sum(e.duration_s for e in exec_hist) / len(exec_hist), 1)
            if exec_hist
            else 0.0
        )

        utilization: list[AgentUtilizationPoint] = []
        for agent in self.agents:
            total_t = agent.active_time_s + agent.idle_time_s + agent.faulted_time_s
            util_pct = round((agent.active_time_s / total_t) * 100.0, 1) if total_t > 0 else 0.0
            utilization.append(
                AgentUtilizationPoint(
                    agent_id=agent.agent_id,
                    utilization_pct=util_pct,
                    active_s=round(agent.active_time_s, 1),
                    idle_s=round(agent.idle_time_s, 1),
                    faulted_s=round(agent.faulted_time_s, 1),
                    tasks_completed=agent.tasks_completed,
                )
            )

        analytics = AnalyticsSnapshot(
            task_completion_rate_pct=completion_rate,
            avg_fault_recovery_ms=avg_recovery,
            avg_mission_execution_s=avg_exec,
            comm_overhead_reduction_pct=comm_stats.bandwidth_saving_pct,
            agent_utilization=utilization,
            battery_history=list(self.battery_history),
            completion_history=list(self.completion_history),
            recovery_history=list(rec_hist),
            task_execution_history=list(exec_hist[-15:]),
        )

        return SimulationSnapshot(
            overview=overview,
            drones=[a.to_telemetry(self.sim_time_s) for a in self.agents],
            waypoints=ALL_WAYPOINTS,
            tasks=list(self.tasks),
            recent_bids=list(self.efadto.recent_bids[:18]),
            comm_stats=comm_stats,
            comm_series=list(self.bus.history),
            fault_recovery=self.fault_detector.snapshot(self.agents_by_id, self.sim_time_s),
            analytics=analytics,
            activity_log=list(self.activity_log),
        )

    def subscribe(self) -> asyncio.Queue[dict]:
        q: asyncio.Queue[dict] = asyncio.Queue(maxsize=10)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue[dict]) -> None:
        self._subscribers.discard(q)

    async def _broadcast(self, payload: dict) -> None:
        for q in list(self._subscribers):
            if q.full():
                try:
                    q.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                pass
