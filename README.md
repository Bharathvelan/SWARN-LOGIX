# SWARM-LOGIX

**Fault-Aware Decentralized Multi-Agent Coordination for Autonomous Logistics**

SWARM-LOGIX is a real-time monitoring and simulation platform demonstrating **EFADTO (Event-Triggered Fault-Aware Distributed Task Ownership)** across an autonomous three-drone logistics swarm (`DRONE-A`, `DRONE-B`, `DRONE-C`).

> [!IMPORTANT]
> **Observer-Only Interface & Simulated Environment**
> - This dashboard is strictly a **monitoring and visualization console**. It does **not** assign tasks or act as a central coordination controller. All task bidding, eligibility checks, ownership claims, lease renewals, and fault handoffs are executed autonomously by individual `DroneAgent` modules in the backend simulation.
> - All coordinates `(X, Y, Z)`, battery discharge curves, communication overhead comparisons, and mission timings are **simulation data** generated inside a synthetic local airspace (`1000m × 700m`), pending integration with physical PX4/MAVLink telemetry or Gazebo SITL.

---

## Architecture & Key Capabilities

### 1. Decentralized EFADTO Protocol (`backend/app/efadto.py`)
- **Distributed Bidding**: Each autonomous drone evaluates incoming or vacated delivery tasks locally using remaining battery margin, 3D travel distance, and current workload.
- **Battery-Aware Eligibility**: Drones with insufficient post-task energy reserve (`< 15%` critical reserve) automatically mark themselves ineligible; drones below `30%` raise low-battery warnings.
- **Versioned Task Records & Bounded Leases**: Every ownership claim increments a monotonic record `version` (`v1 -> v2 -> v3...`) and establishes a time-bounded lease (`4.5s` TTL) renewed event-triggeredly by healthy owners.
- **Split-Brain Prevention**: Stale-version owners or reconnecting drones cannot hijack tasks that already progressed to a higher version under peer consensus.

### 2. Peer-Based Fault Detection & Recovery (`backend/app/fault_detection.py`)
- **Non-Immediate Failure Guard**: Missing a single heartbeat (`>= 2.0s`) logs a `HEARTBEAT_MISSED` warning and marks communication `DEGRADED` without declaring permanent failure.
- **Timeout & Lease Invalidation**: Continued silence (`>= 3.2s`) transitions the node to `SUSPECTED_FAILURE`, validates/invalidates unfinished task leases, triggers peer re-bidding, and awards ownership to the best eligible healthy drone.
- **Confirmed Failure & Recovery**: Persistent silence (`>= 7.5s`) transitions `SUSPECTED_FAILURE -> FAILED`. Restoring the link re-synchronizes the agent cleanly with current peer task versions.

### 3. Event-Triggered Communication (`backend/app/communication.py`)
- Tracks real-time counts of `HEARTBEAT`, `TASK_ANNOUNCEMENT`, `TASK_BID`, `OWNERSHIP_CLAIM`, `LEASE_RENEWAL`, `FAULT_NOTIFICATION`, and `REASSIGNMENT` packets.
- Computes a transparent comparison against a simulated `2.0 Hz` periodic central-polling baseline.

### 4. Dashboard Modules (`frontend/src/components/`)
1. **Main Overview**: 3 total agents, active/failed counts, available/completed/pending tasks, mesh status, mission state.
2. **Live Drone Monitoring**: Dedicated `DRONE A`, `DRONE B`, `DRONE C` telemetry cards with green/yellow/red indicators.
3. **2D Mission Map**: Interactive `React Leaflet` (`L.CRS.Simple`) simulation airspace with animated drones, flight trails, routes, depots, delivery points, completed markers, and fault zones.
4. **Decentralized Task Allocation (EFADTO)**: Versioned task ownership table, lease countdowns, and live distributed bid feed.
5. **Fault Detection & Recovery**: Live 5-step fault recovery pipeline + `SIMULATE DRONE FAILURE` and `Restore Drone Connection` triggers.
6. **Event-Triggered Communication**: Packet breakdown + event-triggered vs. simulated periodic baseline area chart.
7. **Energy Management**: Battery levels, Wh consumed, estimated remaining range/tasks, low-battery warnings, and eligibility status.
8. **Performance Analytics**: Six interactive `Recharts` plots explicitly labeled `SIMULATION DATA`.
9. **Activity Log**: Timestamped, category-filterable event stream (`SYSTEM`, `EFADTO`, `FAULTS`, `MISSIONS`).
10. **Simulation Controls**: Start, Pause, Reset, Generate New Task, Simulate Drone Failure (auto or targeted), Restore Drone Connection, and 1x/2x time scale.

---

## Project Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI REST controls & WebSocket telemetry server
│   │   ├── models.py            # Pydantic v2 telemetry, task, bid & snapshot schemas
│   │   ├── sample_data.py       # Synthetic depots, delivery waypoints & task templates
│   │   ├── tasks.py             # Versioned TaskRecord & distance/energy estimation
│   │   ├── agents.py            # Autonomous DroneAgent (bidding, flight, battery, leases)
│   │   ├── communication.py     # Event-triggered P2P bus + periodic baseline model
│   │   ├── efadto.py            # EFADTO distributed bidding & lease expiration logic
│   │   ├── fault_detection.py   # Peer watchdog, non-immediate timeout & task recovery
│   │   └── simulation.py        # Async tick loop & snapshot broadcaster
│   ├── tests/
│   │   └── test_simulation.py   # Unit & FastAPI/WebSocket integration tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/          # Modular dashboard panels & React Leaflet MissionMap
│   │   ├── hooks/               # useSwarmTelemetry WebSocket + REST control hook
│   │   ├── types/               # TypeScript telemetry interfaces
│   │   ├── utils/               # Shared color/status/time formatters
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── index.css
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.ts           # Proxies /api and /ws to FastAPI (127.0.0.1:8000)
├── docs/
│   └── INTEGRATION_GUIDE.md     # ROS 2, PX4, MAVLink, ESP32 & Gazebo integration guide
├── requirements.txt
├── start_dev.ps1                # Windows helper to launch backend & frontend together
└── README.md
```

---

## Installation & Running Locally

### Prerequisites
- **Python 3.11+** (tested on Python 3.13)
- **Node.js 18+** and **npm**

### 1. Backend Setup (FastAPI + WebSocket)

```bash
python -m venv backend/.venv
# Windows PowerShell:
backend/.venv/Scripts/Activate.ps1
# macOS / Linux:
# source backend/.venv/bin/activate

pip install -r backend/requirements.txt
```

Start the FastAPI telemetry & simulation server:

```bash
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Verify backend health at `http://127.0.0.1:8000/api/health`.

### 2. Frontend Setup (React + TypeScript + Vite)

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the dashboard at **`http://localhost:5173`**.

*(Vite automatically proxies `/api/*` and `/ws` to `http://127.0.0.1:8000`.)*

### 3. Running Automated Tests

```bash
cd backend
.venv/Scripts/python.exe -m pytest -v
```

---

## Deploying to Vercel + Render

Because SWARM-LOGIX runs a stateful asynchronous Python WebSocket simulation loop, deploy the backend and frontend as two linked services:

1. **Backend (Render / Railway / Docker)**:
   - Use the included [`render.yaml`](render.yaml) or [`backend/Dockerfile`](backend/Dockerfile) to deploy `backend/` as a persistent Python Web Service (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
2. **Frontend (Vercel)**:
   - Import this repository in Vercel (`vercel.json` at the repo root automatically builds `frontend/` into `frontend/dist`).
   - Add environment variables in Vercel Project Settings:
     - `VITE_API_BASE=https://<your-backend-host>`
     - `VITE_WS_URL=wss://<your-backend-host>/ws`
   - Alternatively, you can enter the backend URL directly in the UI connection prompt or pass `?backend=https://<your-backend-host>`.

---

## Future Hardware & SITL Integration

Detailed setup instructions, ROS 2 DDS topic schemas, MAVLink telemetry mappings, ESP32 ESP-NOW packet layouts, and Gazebo SITL workflows are documented in [`docs/INTEGRATION_GUIDE.md`](docs/INTEGRATION_GUIDE.md).
