import { useCallback, useEffect, useRef, useState } from "react";
import type { SimulationSnapshot, TaskPriority } from "../types/telemetry";

export type ConnectionState = "CONNECTING" | "LIVE" | "RECONNECTING" | "OFFLINE";

function getApiBase(): string {
  const envUrl = import.meta.env.VITE_API_BASE as string | undefined;
  return envUrl ? envUrl.replace(/\/$/, "") : "";
}

function getWsUrl(): string {
  const envWs = import.meta.env.VITE_WS_URL as string | undefined;
  if (envWs) return envWs;
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}/ws`;
}

export function useSwarmTelemetry() {
  const [snapshot, setSnapshot] = useState<SimulationSnapshot | null>(null);
  const [connectionState, setConnectionState] = useState<ConnectionState>("CONNECTING");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [actionBusy, setActionBusy] = useState<string | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<number | null>(null);
  const mountedRef = useRef(true);

  const fetchSnapshotFallback = useCallback(async () => {
    try {
      const res = await fetch(`${getApiBase()}/api/state`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: SimulationSnapshot = await res.json();
      if (mountedRef.current) {
        setSnapshot(data);
        setErrorMsg(null);
      }
    } catch (err) {
      if (mountedRef.current) {
        setErrorMsg(err instanceof Error ? err.message : "Failed to reach telemetry backend");
      }
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    let attempt = 0;

    const connect = () => {
      if (!mountedRef.current) return;
      setConnectionState(attempt === 0 ? "CONNECTING" : "RECONNECTING");

      const ws = new WebSocket(getWsUrl());
      wsRef.current = ws;

      ws.onopen = () => {
        if (!mountedRef.current) return;
        attempt = 0;
        setConnectionState("LIVE");
        setErrorMsg(null);
      };

      ws.onmessage = (event) => {
        if (!mountedRef.current) return;
        if (event.data === "pong") return;
        try {
          const parsed: SimulationSnapshot = JSON.parse(event.data);
          setSnapshot(parsed);
        } catch {
          // Ignore non-JSON heartbeat frames
        }
      };

      ws.onerror = () => {
        if (!mountedRef.current) return;
        setErrorMsg("WebSocket link interrupted — attempting automatic reconnect");
      };

      ws.onclose = () => {
        if (!mountedRef.current) return;
        attempt += 1;
        setConnectionState(attempt > 4 ? "OFFLINE" : "RECONNECTING");
        const delayMs = Math.min(4000, 600 + attempt * 500);
        reconnectTimerRef.current = window.setTimeout(connect, delayMs);
      };
    };

    void fetchSnapshotFallback();
    connect();

    const pingInterval = window.setInterval(() => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send("ping");
      }
    }, 8000);

    return () => {
      mountedRef.current = false;
      window.clearInterval(pingInterval);
      if (reconnectTimerRef.current !== null) {
        window.clearTimeout(reconnectTimerRef.current);
      }
      wsRef.current?.close();
    };
  }, [fetchSnapshotFallback]);

  const sendControl = useCallback(
    async (actionName: string, path: string, body?: Record<string, unknown>) => {
      setActionBusy(actionName);
      setErrorMsg(null);
      try {
        const res = await fetch(`${getApiBase()}${path}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: body ? JSON.stringify(body) : undefined,
        });
        if (!res.ok) {
          throw new Error(`Control request failed (${res.status})`);
        }
        const updated: SimulationSnapshot = await res.json();
        if (mountedRef.current) {
          setSnapshot(updated);
        }
      } catch (err) {
        if (mountedRef.current) {
          setErrorMsg(err instanceof Error ? err.message : "Control command failed");
        }
      } finally {
        if (mountedRef.current) {
          setActionBusy(null);
        }
      }
    },
    []
  );

  return {
    snapshot,
    connectionState,
    errorMsg,
    actionBusy,
    startSimulation: () => sendControl("start", "/api/controls/start"),
    pauseSimulation: () => sendControl("pause", "/api/controls/pause"),
    resetSimulation: () => sendControl("reset", "/api/controls/reset"),
    setSimSpeed: (speed: number) => sendControl("speed", "/api/controls/speed", { speed }),
    generateNewTask: (priority?: TaskPriority) =>
      sendControl("generate", "/api/controls/generate-task", priority ? { priority } : {}),
    simulateDroneFailure: (agentId?: string) =>
      sendControl(
        "failure",
        "/api/controls/simulate-failure",
        agentId ? { agent_id: agentId } : {}
      ),
    restoreDroneConnection: (agentId?: string) =>
      sendControl(
        "restore",
        "/api/controls/restore-drone",
        agentId ? { agent_id: agentId } : {}
      ),
  };
}
