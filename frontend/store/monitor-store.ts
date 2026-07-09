import { create } from "zustand";

import type { MonitorState, SystemStatsResponse } from "@/lib/types";

interface MonitorStoreState {
  monitorState: MonitorState;
  systemStats: SystemStatsResponse | null;
  wsConnected: boolean;
  isBusy: boolean;
  setMonitorState: (state: MonitorState) => void;
  setSystemStats: (stats: SystemStatsResponse) => void;
  setWsConnected: (connected: boolean) => void;
  setBusy: (busy: boolean) => void;
}

export const useMonitorStore = create<MonitorStoreState>((set) => ({
  monitorState: "stopped",
  systemStats: null,
  wsConnected: false,
  isBusy: false,
  setMonitorState: (monitorState) => set({ monitorState }),
  setSystemStats: (systemStats) => set({ systemStats }),
  setWsConnected: (wsConnected) => set({ wsConnected }),
  setBusy: (isBusy) => set({ isBusy }),
}));
