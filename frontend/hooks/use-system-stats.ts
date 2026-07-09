"use client";

import { useEffect } from "react";

import { api } from "@/lib/api-client";
import { useMonitorStore } from "@/store/monitor-store";

/** REST poll fallback for system stats. The WebSocket stream already pushes
 * these every ~2s while connected; this hook does one immediate fetch on
 * mount (so the dashboard isn't blank before the first WS tick) and then
 * polls at a slow interval purely as a safety net if the socket drops and
 * hasn't reconnected yet. */
export function useSystemStatsPoll(intervalMs = 5000): void {
  const setSystemStats = useMonitorStore((s) => s.setSystemStats);
  const wsConnected = useMonitorStore((s) => s.wsConnected);

  useEffect(() => {
    let cancelled = false;

    const fetchStats = async () => {
      try {
        const stats = await api.systemStats();
        if (!cancelled) setSystemStats(stats);
      } catch {
        // Backend not reachable yet -- next tick will retry.
      }
    };

    void fetchStats();

    if (wsConnected) return () => {
      cancelled = true;
    };

    const id = setInterval(fetchStats, intervalMs);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [intervalMs, setSystemStats, wsConnected]);
}
