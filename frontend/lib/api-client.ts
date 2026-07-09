import { API_BASE_URL } from "@/lib/constants";
import type {
  DetectionResponse,
  DetectTextRequest,
  HealthResponse,
  HistoryListResponse,
  MonitorActionResponse,
  RiskLevel,
  SensitiveDataType,
  SettingsResponse,
  SettingsUpdateRequest,
  SystemStatsResponse,
} from "@/lib/types";

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly detail?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });

  if (!res.ok) {
    let detail: unknown;
    try {
      detail = await res.json();
    } catch {
      detail = undefined;
    }
    throw new ApiError(`Request to ${path} failed with ${res.status}`, res.status, detail);
  }

  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  health: () => request<HealthResponse>("/health"),

  systemStats: () => request<SystemStatsResponse>("/system"),

  getSettings: () => request<SettingsResponse>("/settings"),

  updateSettings: (changes: SettingsUpdateRequest) =>
    request<SettingsResponse>("/settings", {
      method: "POST",
      body: JSON.stringify(changes),
    }),

  startMonitor: () => request<MonitorActionResponse>("/monitor/start", { method: "POST" }),

  stopMonitor: () => request<MonitorActionResponse>("/monitor/stop", { method: "POST" }),

  detectText: (payload: DetectTextRequest) =>
    request<DetectionResponse>("/detect/text", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  detectImage: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return fetch(`${API_BASE_URL}/detect/image`, { method: "POST", body: form }).then(async (res) => {
      if (!res.ok) throw new ApiError(`Image detection failed with ${res.status}`, res.status);
      return (await res.json()) as DetectionResponse;
    });
  },

  history: (params?: {
    limit?: number;
    offset?: number;
    riskLevel?: RiskLevel;
    dataType?: SensitiveDataType;
  }) => {
    const search = new URLSearchParams();
    if (params?.limit) search.set("limit", String(params.limit));
    if (params?.offset) search.set("offset", String(params.offset));
    if (params?.riskLevel) search.set("risk_level", params.riskLevel);
    if (params?.dataType) search.set("data_type", params.dataType);
    const qs = search.toString();
    return request<HistoryListResponse>(`/history${qs ? `?${qs}` : ""}`);
  },

  clearHistory: () => request<void>("/history", { method: "DELETE" }),
};
