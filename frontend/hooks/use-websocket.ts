"use client";

import { useEffect, useRef } from "react";

import { EdgeGuardSocket } from "@/lib/websocket-client";
import type {
  DetectionResponse,
  MonitorState,
  SystemStatsResponse,
  WsEvent,
} from "@/lib/types";
import { useAlertsStore } from "@/store/alerts-store";
import { useMonitorStore } from "@/store/monitor-store";

/** Opens the `/ws/events` channel once for the whole app and fans incoming
 * events out into the monitor + alerts stores. Mount this once near the
 * root (see `app/providers.tsx`) rather than per-component. */
export function useEventStream(): void {
  const socketRef = useRef<EdgeGuardSocket | null>(null);
  const setMonitorState = useMonitorStore((s) => s.setMonitorState);
  const setSystemStats = useMonitorStore((s) => s.setSystemStats);
  const setWsConnected = useMonitorStore((s) => s.setWsConnected);
  const addDetection = useAlertsStore((s) => s.addDetection);

  useEffect(() => {
    const socket = new EdgeGuardSocket("/ws/events");
    socketRef.current = socket;

    const offMessage = socket.onMessage((event: WsEvent) => {
      switch (event.type) {
        case "system.stats_updated": {
          const payload = event.payload as { stats: SystemStatsResponse };
          setSystemStats(payload.stats);
          break;
        }
        case "monitor.started":
        case "monitor.stopped":
        case "monitor.error": {
          const payload = event.payload as { state?: MonitorState };
          if (payload.state) setMonitorState(payload.state);
          break;
        }
        case "detection.created": {
          const payload = event.payload as { detection: DetectionResponse };
          if (payload.detection) addDetection(payload.detection);
          break;
        }
        default:
          break;
      }
    });

    const offStatus = socket.onStatusChange(setWsConnected);

    socket.connect();

    return () => {
      offMessage();
      offStatus();
      socket.close();
    };
  }, [setMonitorState, setSystemStats, setWsConnected, addDetection]);
}
