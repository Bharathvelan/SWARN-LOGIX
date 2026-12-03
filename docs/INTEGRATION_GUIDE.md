# SWARM-LOGIX Integration Guide (ROS 2 · PX4 · MAVLink · ESP32 · Gazebo)

> **Current Implementation Status:** SWARM-LOGIX currently operates exclusively as a self-contained **Python simulated multi-agent environment**. No physical flight controller, GPS receiver, ROS 2 DDS bus, or ESP32 radio hardware is attached by default.

This document specifies how to replace the simulated physics and in-memory `CommunicationBus` in `backend/app/` with live middleware and hardware links while preserving the **observer-only dashboard boundary**.

---

## 1. Architectural Separation Strategy

Keep the FastAPI + React UI strictly decoupled from flight decisions:

```text
[Drone A Companion Computer] ──┐
[Drone B Companion Computer] ──┼──(ROS 2 DDS / ESP32 Mesh)──> [Telemetry Adapter] ──> [FastAPI WebSocket] ──> [React UI]
[Drone C Companion Computer] ──┘                                 (Read-Only Mirror)         (Observer)
```

In production or Gazebo SITL:
- `agents.py` and `efadto.py` move onto each drone's companion computer (e.g., Raspberry Pi / Jetson Orin Nano running ROS 2).
- The FastAPI server becomes a pure **read-only DDS / serial telemetry subscriber** + optional operator simulation-injection bridge (during SITL testing).

---

## 2. ROS 2 Integration (Humble / Jazzy)

### Recommended Packages
- `rclpy` (Python ROS 2 client library)
- `px4_msgs` (for direct uXRCE-DDS integration with PX4)
- `rosbridge_suite` (optional alternative for WebSocket JSON bridging)

### Topic & QoS Mapping

| EFADTO Concept | ROS 2 Topic | Message Structure | QoS Profile |
|---|---|---|---|
| Agent Heartbeat | `/swarm/<agent_id>/heartbeat` | `{agent_id, status, battery_pct, seq, stamp}` | `BEST_EFFORT`, `KEEP_LAST(1)` |
| Task Announcement | `/swarm/efadto/task_announce` | `{task_id, priority, pickup, dropoff, version}` | `RELIABLE`, `TRANSIENT_LOCAL` |
| Distributed Bid | `/swarm/efadto/bids` | `{task_id, agent_id, eligible, score, battery_pct}` | `RELIABLE`, `VOLATILE` |
| Ownership Claim & Lease | `/swarm/efadto/ownership` | `{task_id, owner_id, version, lease_ttl_s}` | `RELIABLE`, `TRANSIENT_LOCAL` |
| Fault Notification | `/swarm/efadto/faults` | `{suspected_id, detector_id, missed_hb, stamp}` | `RELIABLE`, `VOLATILE` |

### Adapter Pattern (`ros2_telemetry_bridge.py` skeleton)
Create an optional background ROS 2 node alongside FastAPI that subscribes to `/swarm/#` topics and populates `SimulationSnapshot` structs pushed to `/ws`, replacing `SimulationEngine.step_once()` when `SWARM_MODE=ros2`.

---

## 3. PX4 Autopilot & MAVLink Integration

### Telemetry Mapping
Using `uXRCE-DDS` (ROS 2) or `MAVSDK-Python` over UDP/UART:

| SWARM-LOGIX Telemetry Field | MAVLink Message / PX4 Topic | Notes |
|---|---|---|
| `position (x, y, z)` | `LOCAL_POSITION_NED` / `vehicle_local_position` | Convert NED `(N, E, -D)` -> `(X=E, Y=N, Z=-D)` meters |
| `heading_deg` | `ATTITUDE` / `vehicle_attitude` | Extract yaw converted to `0..360°` |
| `battery_pct`, `energy_consumed_wh` | `BATTERY_STATUS` / `battery_status` | Read `remaining`, `mah_consumed`, cell voltage |
| `operational_status` | `HEARTBEAT` + `EXTENDED_SYS_STATE` | Map `armed_state` & `landed_state` |

### Offboard Mission Execution
When an agent wins an EFADTO auction locally:
1. Agent sets PX4 Offboard mode (`MAV_CMD_DO_SET_MODE`) or uploads mission waypoints (`MISSION_ITEM_INT`).
2. Local PX4 failsafes (`COM_OBL_RC_ACT`, `NAV_RCL_ACT`, `RTL_RETURN_ALT`) remain active on the flight controller regardless of dashboard connectivity.

---

## 4. ESP32 Companion Mesh (ESP-NOW / Wi-Fi Mesh)

For resilient out-of-band fault detection when primary Wi-Fi/telemetry degrades:

### Role of ESP32 Nodes
- Mounted on each drone (`UART` to companion SBC or Pixhawk telemetry port) + 1 ground-station ESP32 receiver connected via USB-Serial to the FastAPI host.
- Broadcasts lightweight event-triggered frames over **ESP-NOW** (~250 bytes max payload):

```json
{
  "t": "HB",
  "id": "DRONE-A",
  "st": 1,
  "bat": 86.4,
  "tsk": "TSK-101",
  "ver": 2,
  "seq": 412
}
```

### Ground Gateway Ingestion
Read newline-delimited JSON packets using `pyserial` (`115200` baud) inside a FastAPI background task:
- Missing frames on the ESP32 side trigger the exact same `FIRST_MISS_THRESHOLD_S` -> `SUSPECTED_FAILURE` -> `CONFIRMED_FAILURE` state machine without false positives on single packet drops.

---

## 5. Gazebo Simulation (PX4 SITL)

To test multi-agent EFADTO with realistic 3D quadrotor dynamics before real flights:
1. Launch 3 PX4 SITL instances in Gazebo Harmonic with distinct `PX4_SYS_AUTOSTART` and `PX4_GZ_MODEL_POSE` offsets matching `DEPOT-A`, `DEPOT-B`, `DEPOT-C`.
2. Start `MicroXRCEAgent udp4 -p 8888`.
3. Run each `DroneAgent` process with its ROS_NAMESPACE (`/px4_1`, `/px4_2`, `/px4_3`).
4. Simulate link failure during SITL by dropping DDS traffic for one instance (e.g., pausing its ROS 2 heartbeat publisher) and verifying task lease expiration and autonomous handoff on the SWARM-LOGIX dashboard.
