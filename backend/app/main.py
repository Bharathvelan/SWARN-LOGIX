"""FastAPI application and WebSocket server for SWARM-LOGIX."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .models import (
    GenerateTaskRequest,
    RestoreDroneRequest,
    SimulateFailureRequest,
    SimulationSnapshot,
    SpeedRequest,
)
from .simulation import SimulationEngine, TICK_INTERVAL_S


engine = SimulationEngine()


async def _simulation_loop(sim: SimulationEngine) -> None:
    while True:
        await asyncio.sleep(TICK_INTERVAL_S)
        await sim.step_once()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = asyncio.create_task(_simulation_loop(engine))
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


@app.websocket("/ws")
async def websocket_telemetry(websocket: WebSocket) -> None:
    await websocket.accept()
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
