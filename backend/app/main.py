"""FastAPI application and WebSocket server for SWARM-LOGIX."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .models import (
    GenerateTaskRequest,
    RestoreDroneRequest,
    SimulateFailureRequest,
    SimulationSnapshot,
    SpeedRequest,
    TaskPriority,
)
from .simulation import SimulationEngine, TICK_INTERVAL_S


engine = SimulationEngine()
_loop_task: asyncio.Task[None] | None = None


async def _simulation_loop(sim: SimulationEngine) -> None:
    while True:
        await asyncio.sleep(TICK_INTERVAL_S)
        await sim.step_once()


def _ensure_loop_started() -> asyncio.Task[None]:
    global _loop_task
    loop = asyncio.get_running_loop()
    if _loop_task is None or _loop_task.done() or _loop_task.get_loop() is not loop:
        _loop_task = asyncio.create_task(_simulation_loop(engine))
    return _loop_task


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = _ensure_loop_started()
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="SWARM-LOGIX Telemetry & Simulation API",
    description=(
        "Observer telemetry server and decentralized multi-agent EFADTO simulation harness. "
        "Task decisions belong to autonomous drone agent modules, not the UI."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health_check() -> dict:
    snap = await engine.get_snapshot()
    return {
        "status": "ok",
        "project": "SWARM-LOGIX",
        "environment_mode": snap.overview.environment_mode,
        "coordinator_mode": snap.overview.coordinator_mode,
        "sim_time_s": snap.overview.sim_time_s,
    }


@app.get("/api/state", response_model=SimulationSnapshot)
async def get_state() -> SimulationSnapshot:
    _ensure_loop_started()
    return await engine.get_snapshot()


@app.post("/api/controls/start", response_model=SimulationSnapshot)
async def start_simulation() -> SimulationSnapshot:
    return await engine.start_simulation()


@app.post("/api/controls/pause", response_model=SimulationSnapshot)
async def pause_simulation() -> SimulationSnapshot:
    return await engine.pause_simulation()


@app.post("/api/controls/reset", response_model=SimulationSnapshot)
async def reset_simulation() -> SimulationSnapshot:
    return await engine.reset_simulation()


@app.post("/api/controls/speed", response_model=SimulationSnapshot)
async def set_simulation_speed(body: SpeedRequest) -> SimulationSnapshot:
    return await engine.set_speed(body.speed)


@app.post("/api/controls/generate-task", response_model=SimulationSnapshot)
async def generate_task(body: GenerateTaskRequest | None = None) -> SimulationSnapshot:
    priority = body.priority if body else None
    return await engine.generate_new_task(priority=priority)


@app.post("/api/controls/simulate-failure", response_model=SimulationSnapshot)
async def simulate_failure(body: SimulateFailureRequest | None = None) -> SimulationSnapshot:
    agent_id = body.agent_id if body else None
    return await engine.simulate_drone_failure(agent_id=agent_id)


@app.post("/api/controls/restore-drone", response_model=SimulationSnapshot)
async def restore_drone(body: RestoreDroneRequest | None = None) -> SimulationSnapshot:
    agent_id = body.agent_id if body else None
    return await engine.restore_drone_connection(agent_id=agent_id)


@app.get("/api/integration/roadmap")
async def get_integration_roadmap() -> dict:
    return {
        "hardware_connected": False,
        "status": "SIMULATED_ENVIRONMENT_ONLY",
        "planned_stack": [
            {
                "layer": "ROS 2 (Humble / Jazzy)",
                "role": "Peer DDS discovery, /swarm/<agent_id>/heartbeat & /efadto/bid topics",
                "status": "Planned Adapter",
            },
            {
                "layer": "PX4 Autopilot + MAVLink",
                "role": "Offboard setpoint execution, battery telemetry (SYS_STATUS / BATTERY_STATUS), GLOBAL_POSITION_INT",
                "status": "Planned Adapter",
            },
            {
                "layer": "ESP32 Mesh Bridge",
                "role": "Low-latency ESP-NOW / Wi-Fi Mesh backup heartbeat & fault-beacon transceiver",
                "status": "Planned Hardware Node",
            },
            {
                "layer": "Gazebo Harmonic / Ignition SITL",
                "role": "3D multi-UAV physics & sensor validation prior to flight test",
                "status": "Planned SITL Target",
            },
        ],
    }


async def _dispatch_ws_action(msg: str) -> None:
    if msg == "ping":
        return
    if msg == "snapshot":
        return
    try:
        data = json.loads(msg)
    except json.JSONDecodeError:
        return
    action = data.get("action")
    if action == "start":
        await engine.start_simulation()
    elif action == "pause":
        await engine.pause_simulation()
    elif action == "reset":
        await engine.reset_simulation()
    elif action == "speed":
        spd = float(data.get("speed", 1.0))
        await engine.set_speed(max(0.5, min(4.0, spd)))
    elif action == "generate":
        raw_p = data.get("priority")
        priority = TaskPriority(raw_p) if raw_p else None
        await engine.generate_new_task(priority=priority)
    elif action == "failure":
        await engine.simulate_drone_failure(agent_id=data.get("agent_id"))
    elif action == "restore":
        await engine.restore_drone_connection(agent_id=data.get("agent_id"))


@app.websocket("/ws")
async def websocket_telemetry(websocket: WebSocket) -> None:
    await websocket.accept()
    _ensure_loop_started()
    queue = engine.subscribe()

    async def sender_loop() -> None:
        initial = await engine.get_snapshot()
        await websocket.send_json(initial.model_dump())
        while True:
            payload = await queue.get()
            await websocket.send_json(payload)

    async def receiver_loop() -> None:
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text("pong")
            elif msg == "snapshot":
                snap = await engine.get_snapshot()
                await websocket.send_json(snap.model_dump())
            else:
                await _dispatch_ws_action(msg)

    sender_task = asyncio.create_task(sender_loop())
    receiver_task = asyncio.create_task(receiver_loop())
    try:
        done, pending = await asyncio.wait(
            {sender_task, receiver_task},
            return_when=asyncio.FIRST_COMPLETED,
        )
        for p in pending:
            p.cancel()
        for d in done:
            exc = d.exception()
            if exc and not isinstance(exc, (WebSocketDisconnect, asyncio.CancelledError)):
                raise exc
    except WebSocketDisconnect:
        pass
    finally:
        for t in (sender_task, receiver_task):
            if not t.done():
                t.cancel()
        engine.unsubscribe(queue)
