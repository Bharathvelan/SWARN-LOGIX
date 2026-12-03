"""Versioned decentralized task records and logistics task factory for SWARM-LOGIX."""

from __future__ import annotations

from datetime import datetime, timezone
import random
from .models import (
    OwnershipStatus,
    Position3D,
    TaskPriority,
    TaskRecord,
    TaskStatus,
    Waypoint,
)
from .sample_data import TASK_TEMPLATES, distance_3d, pick_random_task_spec, waypoint_by_id


BATTERY_CAPACITY_WH = 180.0
ENERGY_PCT_PER_METER = 0.026  # Simulation model: ~2.6% per 100m
PAYLOAD_HOVER_OVERHEAD_PCT = 2.5
DEFAULT_LEASE_TTL_S = 4.5


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def estimate_task_distance_and_energy(
    pickup: Position3D, dropoff: Position3D
) -> tuple[float, float, float]:
    """Compute nominal leg distance (pickup -> dropoff) and estimated energy demand."""
    leg_m = distance_3d(pickup, dropoff)
    # Include nominal approach + climb/descent margin
    effective_m = max(120.0, leg_m * 1.25)
    energy_pct = round(effective_m * ENERGY_PCT_PER_METER + PAYLOAD_HOVER_OVERHEAD_PCT, 1)
    energy_wh = round((energy_pct / 100.0) * BATTERY_CAPACITY_WH, 1)
    return round(leg_m, 1), energy_pct, energy_wh


class TaskFactory:
    def __init__(self, seed: int = 42) -> None:
        self._rng = random.Random(seed)
        self._seq = 100

    def reset(self, seed: int = 42) -> None:
        self._rng = random.Random(seed)
        self._seq = 100

    def create_task(
        self,
        title: str,
        priority: TaskPriority,
        pickup: Waypoint,
        dropoff: Waypoint,
    ) -> TaskRecord:
        self._seq += 1
        dist_m, energy_pct, energy_wh = estimate_task_distance_and_energy(
            pickup.position, dropoff.position
        )
        return TaskRecord(
            task_id=f"TSK-{self._seq}",
            title=title,
            priority=priority,
            pickup_zone=f"{pickup.id} ({pickup.name})",
            dropoff_zone=f"{dropoff.id} ({dropoff.name})",
            pickup_position=pickup.position,
            dropoff_position=dropoff.position,
            distance_m=dist_m,
            estimated_energy_pct=energy_pct,
            estimated_energy_wh=energy_wh,
            assigned_drone=None,
            owner_id=None,
            ownership_status=OwnershipStatus.UNCLAIMED,
            version=1,
            lease_ttl_s=DEFAULT_LEASE_TTL_S,
            lease_remaining_s=0.0,
            lease_expires_at=None,
            status=TaskStatus.AVAILABLE,
            progress_pct=0.0,
            created_at=utc_now_iso(),
            reassignment_count=0,
        )

    def create_seeded_tasks(self) -> list[TaskRecord]:
        tasks: list[TaskRecord] = []
        for title, priority, pickup_id, dropoff_id in TASK_TEMPLATES[:5]:
            tasks.append(
                self.create_task(
                    title=title,
                    priority=priority,
                    pickup=waypoint_by_id(pickup_id),
                    dropoff=waypoint_by_id(dropoff_id),
                )
            )
        return tasks

    def create_random_task(self, priority_override: TaskPriority | None = None) -> TaskRecord:
        title, priority, pickup, dropoff = pick_random_task_spec(
            self._rng, priority_override=priority_override
        )
        return self.create_task(
            title=title, priority=priority, pickup=pickup, dropoff=dropoff
        )
