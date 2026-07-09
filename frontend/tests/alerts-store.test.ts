import { beforeEach, describe, expect, it } from "vitest";

import { useAlertsStore } from "@/store/alerts-store";
import type { DetectionResponse } from "@/lib/types";

function makeDetection(overrides: Partial<DetectionResponse> = {}): DetectionResponse {
  return {
    id: crypto.randomUUID(),
    created_at: new Date().toISOString(),
    source: "manual",
    matches: [],
    raw_text_excerpt: "sample",
    risk_level: "medium",
    confidence: 0.8,
    suggested_action: "notify_user",
    llm_verified: false,
    llm_reasoning: null,
    monitor_ref: null,
    ...overrides,
  };
}

describe("useAlertsStore", () => {
  beforeEach(() => {
    useAlertsStore.getState().clear();
  });

  it("starts empty", () => {
    expect(useAlertsStore.getState().detections).toHaveLength(0);
    expect(useAlertsStore.getState().graphPoints).toHaveLength(0);
  });

  it("prepends new detections so the newest is first", () => {
    const first = makeDetection({ id: "a" });
    const second = makeDetection({ id: "b" });
    useAlertsStore.getState().addDetection(first);
    useAlertsStore.getState().addDetection(second);

    const { detections } = useAlertsStore.getState();
    expect(detections.map((d) => d.id)).toEqual(["b", "a"]);
  });

  it("tracks a matching confidence graph point per detection", () => {
    useAlertsStore.getState().addDetection(makeDetection({ confidence: 0.42, risk_level: "high" }));

    const { graphPoints } = useAlertsStore.getState();
    expect(graphPoints).toHaveLength(1);
    expect(graphPoints[0]?.confidence).toBe(0.42);
    expect(graphPoints[0]?.riskLevel).toBe("high");
  });

  it("clear() empties both detections and graph points", () => {
    useAlertsStore.getState().addDetection(makeDetection());
    useAlertsStore.getState().clear();

    expect(useAlertsStore.getState().detections).toHaveLength(0);
    expect(useAlertsStore.getState().graphPoints).toHaveLength(0);
  });
});
