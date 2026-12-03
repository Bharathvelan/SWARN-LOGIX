"""Sample topology, depots, delivery waypoints, and task seed data for SWARM-LOGIX."""

from __future__ import annotations

import math
import random
from .models import Position3D, TaskPriority, Waypoint


DEPOTS: list[Waypoint] = [
    Waypoint(
        id="DEPOT-A",
        name="Alpha Launch Pad",
        zone="Sector Alpha",
        kind="depot",
        position=Position3D(x=140.0, y=150.0, z=0.0),
    ),
    Waypoint(
        id="DEPOT-B",
        name="Bravo Launch Pad",
        zone="Sector Bravo",
        kind="depot",
        position=Position3D(x=500.0, y=115.0, z=0.0),
    ),
    Waypoint(
        id="DEPOT-C",
        name="Charlie Launch Pad",
        zone="Sector Charlie",
        kind="depot",
        position=Position3D(x=860.0, y=160.0, z=0.0),
    ),
]

DELIVERY_ZONES: list[Waypoint] = [
    Waypoint(
        id="Z-MED",
        name="Medical Triage Bay",
        zone="Zone Med-01",
        kind="delivery",
        position=Position3D(x=185.0, y=540.0, z=18.0),
    ),
    Waypoint(
        id="Z-LAB",
        name="Propulsion Test Lab",
        zone="Zone R&D-02",
        kind="delivery",
        position=Position3D(x=420.0, y=585.0, z=22.0),
    ),
    Waypoint(
        id="Z-HGR",
        name="North Hangar 04",
        zone="Zone Hangar-04",
        kind="delivery",
        position=Position3D(x=715.0, y=565.0, z=20.0),
    ),
    Waypoint(
        id="Z-SUB",
        name="West Grid Substation",
        zone="Zone Grid-03",
        kind="delivery",
        position=Position3D(x=165.0, y=355.0, z=16.0),
    ),
    Waypoint(
        id="Z-ASM",
        name="Avionics Assembly Hub",
        zone="Zone Assembly-05",
        kind="delivery",
        position=Position3D(x=535.0, y=375.0, z=24.0),
    ),
    Waypoint(
        id="Z-TST",
        name="Flight Test Apron",
        zone="Zone Apron-06",
        kind="delivery",
        position=Position3D(x=845.0, y=410.0, z=18.0),
    ),
]

ALL_WAYPOINTS: list[Waypoint] = [*DEPOTS, *DELIVERY_ZONES]

INITIAL_AGENT_SPECS = [
    {
        "agent_id": "DRONE-A",
        "callsign": "DRONE A",
        "depot_id": "DEPOT-A",
        "battery_pct": 94.0,
        "cruise_altitude_m": 38.0,
    },
    {
        "agent_id": "DRONE-B",
        "callsign": "DRONE B",
        "depot_id": "DEPOT-B",
        "battery_pct": 89.0,
        "cruise_altitude_m": 46.0,
    },
    {
        "agent_id": "DRONE-C",
        "callsign": "DRONE C",
        "depot_id": "DEPOT-C",
        "battery_pct": 84.0,
        "cruise_altitude_m": 54.0,
    },
]

TASK_TEMPLATES: list[tuple[str, TaskPriority, str, str]] = [
    ("Emergency Trauma Kit", TaskPriority.CRITICAL, "DEPOT-A", "Z-MED"),
    ("Telemetry Sensor Module", TaskPriority.HIGH, "DEPOT-B", "Z-ASM"),
    ("Thermal Battery Cell Pack", TaskPriority.NORMAL, "DEPOT-C", "Z-HGR"),
    ("Flight Controller Spare", TaskPriority.HIGH, "DEPOT-B", "Z-LAB"),
    ("Grid Relay Calibration Unit", TaskPriority.NORMAL, "DEPOT-A", "Z-SUB"),
    ("Lidar Gimbal Assembly", TaskPriority.CRITICAL, "DEPOT-C", "Z-TST"),
    ("Avionics Wiring Harness", TaskPriority.LOW, "DEPOT-A", "Z-ASM"),
    ("Cryo Coolant Cartridge", TaskPriority.HIGH, "DEPOT-B", "Z-HGR"),
    ("RF Mesh Repeater Node", TaskPriority.NORMAL, "DEPOT-C", "Z-LAB"),
]


def distance_3d(a: Position3D, b: Position3D) -> float:
    return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)


def waypoint_by_id(wp_id: str) -> Waypoint:
    for wp in ALL_WAYPOINTS:
        if wp.id == wp_id:
            return wp
    raise KeyError(f"Unknown waypoint: {wp_id}")


def pick_random_task_spec(rng: random.Random, priority_override: TaskPriority | None = None) -> tuple[str, TaskPriority, Waypoint, Waypoint]:
    pickup = rng.choice(DEPOTS + DELIVERY_ZONES[:2])
    dropoff_choices = [z for z in DELIVERY_ZONES if z.id != pickup.id]
    dropoff = rng.choice(dropoff_choices)
    labels = [
        "Priority Payload Pod",
        "Avionics Replacement Kit",
        "Emergency Med-Supply",
        "Battery Cell Transfer",
        "Propulsion Diagnostic Kit",
        "Optical Sensor Package",
        "Micro-Grid Fuse Assembly",
    ]
    priority = priority_override or rng.choices(
        [TaskPriority.CRITICAL, TaskPriority.HIGH, TaskPriority.NORMAL, TaskPriority.LOW],
        weights=[0.2, 0.35, 0.35, 0.1],
        k=1,
    )[0]
    return rng.choice(labels), priority, pickup, dropoff
