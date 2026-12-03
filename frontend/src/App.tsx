import { useState } from "react";
import { AlertTriangle, Loader2 } from "lucide-react";
import { ActivityLogPanel } from "./components/ActivityLogPanel";
import { ArchitectureView } from "./components/ArchitectureView";
import { CommunicationPanel } from "./components/CommunicationPanel";
import { DroneAgentCards } from "./components/DroneAgentCards";
import { EnergyManagementPanel } from "./components/EnergyManagementPanel";
import { FaultRecoveryPanel } from "./components/FaultRecoveryPanel";
import { MissionMap } from "./components/MissionMap";
import { OverviewGrid } from "./components/OverviewGrid";
import { PerformanceAnalyticsPanel } from "./components/PerformanceAnalyticsPanel";
import { SidebarNav, type WorkspaceView } from "./components/SidebarNav";
import { TaskAllocationPanel } from "./components/TaskAllocationPanel";
import { TopControlBar } from "./components/TopControlBar";
import { useSwarmTelemetry } from "./hooks/useSwarmTelemetry";

export default function App() {
  const {
    snapshot,
    connectionState,
    errorMsg,
    actionBusy,
    startSimulation,
    pauseSimulation,
    resetSimulation,
    setSimSpeed,
    generateNewTask,
    simulateDroneFailure,
    restoreDroneConnection,
  } = useSwarmTelemetry();

  const [activeView, setActiveView] = useState<WorkspaceView>("COMMAND");

  if (!snapshot) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#060a13] px-4 text-center">
        <Loader2 className="h-8 w-8 animate-spin text-sky-400" />
        <h1 className="mt-4 text-base font-bold tracking-[0.12em] text-white">SWARM-LOGIX</h1>
        <p className="mt-1 font-mono text-xs text-slate-400">
          Establishing WebSocket telemetry link ({connectionState})...
        </p>
        {errorMsg && (
          <div className="mt-4 rounded-md border border-rose-500/40 bg-rose-500/10 px-4 py-2 text-xs text-rose-200">
            {errorMsg} — Ensure FastAPI backend is running on port 8000.
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col bg-[#060a13] text-slate-100 lg:flex-row">
      <SidebarNav
        activeView={activeView}
        onSelectView={setActiveView}
        drones={snapshot.drones}
        faultActive={snapshot.fault_recovery.active}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <TopControlBar
          activeView={activeView}
          overview={snapshot.overview}
          drones={snapshot.drones}
          connectionState={connectionState}
          actionBusy={actionBusy}
          onStart={startSimulation}
          onPause={pauseSimulation}
          onReset={resetSimulation}
          onGenerateTask={() => generateNewTask()}
          onSimulateFailure={(id) => simulateDroneFailure(id)}
          onRestoreDrone={(id) => restoreDroneConnection(id)}
          onSetSpeed={(spd) => setSimSpeed(spd)}
        />

        <main className="flex-1 space-y-4 p-4 sm:p-5">
          {errorMsg && (
            <div className="flex items-center gap-2 rounded-md border border-amber-500/40 bg-amber-500/10 px-3.5 py-2 text-xs text-amber-200">
              <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400" />
              <span>{errorMsg}</span>
            </div>
          )}

          {/* Always-visible 8-metric precision overview bar (except on Architecture spec page) */}
          {activeView !== "ARCHITECTURE" && <OverviewGrid overview={snapshot.overview} />}

          {activeView === "COMMAND" && (
            <>
              {/* Primary Tactical Row: Map (8 cols) + Stacked Fleet Telemetry (4 cols) */}
              <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
                <div className="xl:col-span-8">
                  <MissionMap
                    drones={snapshot.drones}
                    waypoints={snapshot.waypoints}
                    tasks={snapshot.tasks}
                  />
                </div>
                <div className="xl:col-span-4">
                  <DroneAgentCards
                    drones={snapshot.drones}
                    layout="stack"
                    onSimulateFailure={(id) => simulateDroneFailure(id)}
                    onRestoreDrone={(id) => restoreDroneConnection(id)}
                  />
                </div>
              </div>

              {/* Fault Recovery + Live Activity Log */}
              <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
                <div className="xl:col-span-5">
                  <FaultRecoveryPanel
                    faultRecovery={snapshot.fault_recovery}
                    drones={snapshot.drones}
                    actionBusy={actionBusy}
                    onSimulateFailure={(id) => simulateDroneFailure(id)}
                    onRestoreDrone={(id) => restoreDroneConnection(id)}
                  />
                </div>
                <div className="xl:col-span-7">
                  <ActivityLogPanel
                    entries={snapshot.activity_log}
                    maxHeightClass="max-h-[375px]"
                  />
                </div>
              </div>

              {/* EFADTO Distributed Task Ledger */}
              <TaskAllocationPanel
                tasks={snapshot.tasks}
                recentBids={snapshot.recent_bids}
              />

              {/* Event-Triggered Mesh Communication + Energy Management */}
              <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
                <div className="xl:col-span-7">
                  <CommunicationPanel
                    commStats={snapshot.comm_stats}
                    commSeries={snapshot.comm_series}
                  />
                </div>
                <div className="xl:col-span-5">
                  <EnergyManagementPanel drones={snapshot.drones} />
                </div>
              </div>

              {/* Performance Analytics Suite */}
              <PerformanceAnalyticsPanel
                analytics={snapshot.analytics}
                commSeries={snapshot.comm_series}
              />
            </>
          )}

          {activeView === "EFADTO" && (
            <>
              <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
                <div className="xl:col-span-5">
                  <FaultRecoveryPanel
                    faultRecovery={snapshot.fault_recovery}
                    drones={snapshot.drones}
                    actionBusy={actionBusy}
                    onSimulateFailure={(id) => simulateDroneFailure(id)}
                    onRestoreDrone={(id) => restoreDroneConnection(id)}
                  />
                </div>
                <div className="xl:col-span-7">
                  <ActivityLogPanel
                    entries={snapshot.activity_log}
                    maxHeightClass="max-h-[375px]"
                  />
                </div>
              </div>
              <TaskAllocationPanel
                tasks={snapshot.tasks}
                recentBids={snapshot.recent_bids}
              />
            </>
          )}

          {activeView === "COMM_ENERGY" && (
            <>
              <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
                <div className="xl:col-span-7">
                  <CommunicationPanel
                    commStats={snapshot.comm_stats}
                    commSeries={snapshot.comm_series}
                  />
                </div>
                <div className="xl:col-span-5">
                  <EnergyManagementPanel drones={snapshot.drones} />
                </div>
              </div>
              <DroneAgentCards
                drones={snapshot.drones}
                layout="grid"
                onSimulateFailure={(id) => simulateDroneFailure(id)}
                onRestoreDrone={(id) => restoreDroneConnection(id)}
              />
            </>
          )}

          {activeView === "ANALYTICS" && (
            <>
              <PerformanceAnalyticsPanel
                analytics={snapshot.analytics}
                commSeries={snapshot.comm_series}
              />
              <ActivityLogPanel
                entries={snapshot.activity_log}
                maxHeightClass="max-h-[420px]"
              />
            </>
          )}

          {activeView === "ARCHITECTURE" && <ArchitectureView />}
        </main>
      </div>
    </div>
  );
}
