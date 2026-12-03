"""Automated unit and API tests for SWARM-LOGIX decentralized EFADTO simulation."""

from __future__ import annotations

import asyncio
from fastapi.testclient import TestClient

from app.main import app
from app.models import ActivityEventType, AgentStatus, OwnershipStatus, TaskPriority, TaskStatus
from app.simulation import SimulationEngine


def test_initial_three_agent_decentralized_allocation() -> None:
    engine = SimulationEngine()
    snap = asyncio.run(engine.get_snapshot())

    assert snap.overview.total_agents == 3
    assert [d.agent_id for d in snap.drones] == ["DRONE-A", "DRONE-B", "DRONE-C"]
    assert snap.overview.active_agents == 3
    assert len(snap.tasks) == 5

    assigned = [t for t in snap.tasks if t.owner_id is not None]
    assert len(assigned) == 3
    for task in assigned:
        assert task.version >= 2
        assert task.ownership_status == OwnershipStatus.VERIFIED
        assert task.lease_remaining_s > 0


def test_non_immediate_failure_and_efadto_reassignment() -> None:
    engine = SimulationEngine()
    snap = asyncio.run(engine.simulate_drone_failure(agent_id="DRONE-A"))
    drone_a = next(d for d in snap.drones if d.agent_id == "DRONE-A")
    affected_task_id = snap.fault_recovery.affected_tasks[0]
    original_version = next(t.version for t in snap.tasks if t.task_id == affected_task_id)

    # Immediately after fault injection: NOT permanently failed
    assert drone_a.status != AgentStatus.FAILED

    # Step 2.25s (9 ticks): 1 missed heartbeat warning, still NOT permanent FAILED
    for _ in range(9):
        asyncio.run(engine.step_once())
    snap_mid = asyncio.run(engine.get_snapshot())
    drone_a_mid = next(d for d in snap_mid.drones if d.agent_id == "DRONE-A")
    assert drone_a_mid.missed_heartbeats == 1
    assert drone_a_mid.status != AgentStatus.FAILED

    # Step further through SUSPECTED_FAILURE + lease expiration + reassignment (~3.0s)
    for _ in range(14):
        asyncio.run(engine.step_once())
    snap_rec = asyncio.run(engine.get_snapshot())
    drone_a_rec = next(d for d in snap_rec.drones if d.agent_id == "DRONE-A")
    reassigned_task = next(t for t in snap_rec.tasks if t.task_id == affected_task_id)

    assert drone_a_rec.status in (AgentStatus.SUSPECTED_FAILURE, AgentStatus.FAILED)
    assert reassigned_task.owner_id in ("DRONE-B", "DRONE-C")
    assert reassigned_task.version > original_version
    assert reassigned_task.reassignment_count >= 1
    assert any(e.event_type == ActivityEventType.TASK_REASSIGNED for e in snap_rec.activity_log)

    # Restore DRONE-A and confirm it does not hijack reassigned task
    snap_restored = asyncio.run(engine.restore_drone_connection(agent_id="DRONE-A"))
    restored_task = next(t for t in snap_restored.tasks if t.task_id == affected_task_id)
    assert restored_task.owner_id == reassigned_task.owner_id
    assert any(e.event_type == ActivityEventType.AGENT_RESTORED for e in snap_restored.activity_log)


def test_battery_aware_eligibility_blocks_low_battery_drone() -> None:
    engine = SimulationEngine()
    drone_a = engine.agents_by_id["DRONE-A"]
    drone_a.current_task_id = None
    drone_a.status = AgentStatus.IDLE
    drone_a.battery_pct = 18.0

    # Generate high-distance task; DRONE-A should be marked ineligible
    snap = asyncio.run(engine.generate_new_task(priority=TaskPriority.CRITICAL))
    newest_task = snap.tasks[0]
    bid_a = next((b for b in newest_task.recent_bids if b.agent_id == "DRONE-A"), None)
    if bid_a is not None:
        assert bid_a.eligible is False
        assert "Ineligible" in bid_a.eligibility_reason


def test_fastapi_controls_and_websocket() -> None:
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        assert res.json()["project"] == "SWARM-LOGIX"

        pause_res = client.post("/api/controls/pause")
        assert pause_res.status_code == 200
        assert pause_res.json()["overview"]["sim_paused"] is True

        start_res = client.post("/api/controls/start")
        assert start_res.status_code == 200
        assert start_res.json()["overview"]["sim_paused"] is False

        task_res = client.post("/api/controls/generate-task", json={"priority": "HIGH"})
        assert task_res.status_code == 200
        assert len(task_res.json()["tasks"]) >= 6

        fail_res = client.post("/api/controls/simulate-failure", json={"agent_id": "DRONE-B"})
        assert fail_res.status_code == 200
        assert fail_res.json()["fault_recovery"]["target_agent_id"] == "DRONE-B"

        restore_res = client.post("/api/controls/restore-drone", json={"agent_id": "DRONE-B"})
        assert restore_res.status_code == 200

        reset_res = client.post("/api/controls/reset")
        assert reset_res.status_code == 200
        assert len(reset_res.json()["tasks"]) == 5

        with client.websocket_connect("/ws") as ws:
            initial = ws.receive_json()
            assert initial["overview"]["total_agents"] == 3
            ws.send_text("ping")
            assert ws.receive_text() == "pong"
            ws.send_text('{"action": "pause"}')
            paused_snap = ws.receive_json()
            assert paused_snap["overview"]["sim_paused"] is True
            ws.send_text('{"action": "start"}')
            started_snap = ws.receive_json()
            assert started_snap["overview"]["sim_paused"] is False
