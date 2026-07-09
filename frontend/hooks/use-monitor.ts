"use client";

import { useCallback } from "react";
import { toast } from "sonner";

import { api, ApiError } from "@/lib/api-client";
import { useMonitorStore } from "@/store/monitor-store";

export function useMonitor() {
  const monitorState = useMonitorStore((s) => s.monitorState);
  const isBusy = useMonitorStore((s) => s.isBusy);
  const setMonitorState = useMonitorStore((s) => s.setMonitorState);
  const setBusy = useMonitorStore((s) => s.setBusy);

  const start = useCallback(async () => {
    setBusy(true);
    try {
      const result = await api.startMonitor();
      setMonitorState(result.state);
      toast.success("Monitoring started", { description: "EdgeGuard is watching your screen locally." });
    } catch (err) {
      const message = err instanceof ApiError ? "Could not reach the local backend." : "Failed to start monitoring.";
      toast.error(message);
    } finally {
      setBusy(false);
    }
  }, [setBusy, setMonitorState]);

  const stop = useCallback(async () => {
    setBusy(true);
    try {
      const result = await api.stopMonitor();
      setMonitorState(result.state);
      toast.info("Monitoring stopped");
    } catch {
      toast.error("Failed to stop monitoring.");
    } finally {
      setBusy(false);
    }
  }, [setBusy, setMonitorState]);

  const toggle = useCallback(() => {
    if (monitorState === "running" || monitorState === "starting") {
      void stop();
    } else {
      void start();
    }
  }, [monitorState, start, stop]);

  return { monitorState, isBusy, start, stop, toggle };
}
