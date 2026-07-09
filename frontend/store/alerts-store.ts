import { create } from "zustand";

import { MAX_EVENT_LOG_SIZE, MAX_GRAPH_POINTS } from "@/lib/constants";
import type { DetectionResponse, RiskLevel } from "@/lib/types";

export interface ConfidencePoint {
  timestamp: number;
  confidence: number;
  riskLevel: RiskLevel;
}

interface AlertsStoreState {
  detections: DetectionResponse[];
  graphPoints: ConfidencePoint[];
  addDetection: (detection: DetectionResponse) => void;
  clear: () => void;
}

export const useAlertsStore = create<AlertsStoreState>((set) => ({
  detections: [],
  graphPoints: [],
  addDetection: (detection) =>
    set((state) => ({
      detections: [detection, ...state.detections].slice(0, MAX_EVENT_LOG_SIZE),
      graphPoints: [
        ...state.graphPoints,
        {
          timestamp: new Date(detection.created_at).getTime(),
          confidence: detection.confidence,
          riskLevel: detection.risk_level,
        },
      ].slice(-MAX_GRAPH_POINTS),
    })),
  clear: () => set({ detections: [], graphPoints: [] }),
}));
