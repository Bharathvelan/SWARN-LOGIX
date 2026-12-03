import { Cpu, Layers, Radio, Server } from "lucide-react";

export function ArchitectureView() {
  const stack = [
    {
      title: "ROS 2 (Humble / Jazzy) DDS Peer Bus",
      icon: Layers,
      badge: "PLANNED ADAPTER · NOT CONNECTED",
      topics: ["/swarm/<agent_id>/heartbeat", "/swarm/efadto/bids", "/swarm/efadto/ownership"],
      summary:
        "Deploy each DroneAgent node independently on companion computers (Jetson / Raspberry Pi) using DDS peer discovery. This FastAPI backend becomes a passive WebSocket observer subscribing to DDS topics.",
    },
    {
      title: "PX4 Autopilot + MAVLink Offboard",
      icon: Server,
      badge: "PLANNED FLIGHT CONTROLLER BRIDGE",
      topics: ["BATTERY_STATUS", "LOCAL_POSITION_NED", "EXTENDED_SYS_STATE"],
      summary:
        "Ingest live state via uXRCE-DDS or MAVSDK-Python while executing winning EFADTO delivery waypoints via Offboard setpoints. Local PX4 RTL failsafes remain hardware-autonomous.",
    },
    {
      title: "ESP32 ESP-NOW / Wi-Fi Mesh Sidecar",
      icon: Radio,
      badge: "PLANNED OUT-OF-BAND RADIO",
      topics: ["250B ESP-NOW Heartbeat", "Task Lease Beacon", "UART JSON Ground Gateway"],
      summary:
        "Provides low-latency backup heartbeat & fault notification frames over ESP-NOW when primary Wi-Fi or telemetry links suffer interference, feeding the ground station over USB-Serial.",
    },
    {
      title: "Gazebo Harmonic / Ignition SITL",
      icon: Cpu,
      badge: "PLANNED 3D PHYSICS VALIDATION",
      topics: ["3× PX4 SITL Instances", "MicroXRCEAgent UDP 8888", "Network Drop Injection"],
      summary:
        "Validate 3D quadrotor trajectories, wind load battery consumption, and real packet-drop fault recovery latencies in Gazebo prior to physical flight trials.",
    },
  ];

  return (
    <div className="space-y-4">
      <div className="mnc-panel p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-4">
          <div>
            <h2 className="text-sm font-semibold text-white">
              Decentralized Control Boundary & Future Hardware Integration
            </h2>
            <p className="mt-1 text-xs text-slate-400">
              Current runtime operates in pure Python simulated airspace. All physical hardware and
              SITL adapters listed below are architectural integration blueprints.
            </p>
          </div>
          <span className="rounded border border-amber-500/35 bg-amber-500/10 px-2.5 py-1 font-mono text-[10px] font-semibold text-amber-200">
            SIMULATION PROTOTYPE · NO LIVE HARDWARE ATTACHED
          </span>
        </div>

        <div className="mt-4 rounded-md border border-slate-800/80 bg-[#070c16] p-4 font-mono text-xs text-slate-300">
          <div className="text-[10px] uppercase tracking-wider text-sky-400">
            Dataflow Boundary
          </div>
          <div className="mt-2 overflow-x-auto whitespace-nowrap text-slate-200">
            [DRONE-A / B / C Companion Nodes] ──(EFADTO P2P Consensus)──▶ [Read-Only Telemetry Bus] ──(WebSocket)──▶ [SWARM-LOGIX UI]
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {stack.map((item) => {
          const Icon = item.icon;
          return (
            <div key={item.title} className="mnc-panel p-5">
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <div className="rounded-md border border-slate-800 bg-[#070c16] p-2">
                    <Icon className="h-4 w-4 text-sky-400" />
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold text-white">{item.title}</h3>
                    <span className="font-mono text-[10px] text-indigo-300">{item.badge}</span>
                  </div>
                </div>
              </div>

              <p className="mt-3 text-xs leading-relaxed text-slate-400">{item.summary}</p>

              <div className="mt-3 flex flex-wrap gap-1.5 border-t border-slate-800/80 pt-3">
                {item.topics.map((tp) => (
                  <span
                    key={tp}
                    className="rounded border border-slate-800 bg-[#070c16] px-2 py-0.5 font-mono text-[10px] text-slate-300"
                  >
                    {tp}
                  </span>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
