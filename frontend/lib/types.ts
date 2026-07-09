// Mirrors backend/app/api/schemas.py and backend/app/domain/enums.py exactly.
// Keep in sync with the FastAPI response models -- these are the wire contract.

export type RiskLevel = "safe" | "low" | "medium" | "high" | "critical";

export type SensitiveDataType =
  | "email"
  | "password"
  | "credit_card"
  | "phone_number"
  | "api_key"
  | "aws_key"
  | "azure_key"
  | "jwt"
  | "oauth_token"
  | "private_key"
  | "ssh_key"
  | "ip_address"
  | "passport_number"
  | "national_id"
  | "driving_license"
  | "bank_account"
  | "iban"
  | "crypto_wallet"
  | "personal_name"
  | "medical_info"
  | "source_code_secret";

export type SuggestedAction =
  | "none"
  | "blur_screen"
  | "notify_user"
  | "lock_screen"
  | "close_application";

export type MonitorSource = "screen" | "webcam" | "manual";

export type MonitorState = "stopped" | "starting" | "running" | "stopping" | "error";

export type InferenceBackend = "llama_cpp" | "executorch" | "none";

export type EventType =
  | "detection.created"
  | "monitor.started"
  | "monitor.stopped"
  | "monitor.error"
  | "settings.updated"
  | "system.stats_updated"
  | "model.loaded"
  | "model.load_failed";

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  environment: string;
}

export interface SystemStatsResponse {
  cpu_percent: number;
  ram_percent: number;
  ram_used_mb: number;
  ram_total_mb: number;
  model_loaded: boolean;
  model_name: string | null;
  backend: InferenceBackend;
  monitor_state: string;
  uptime_seconds: number;
  architecture: string;
  tokens_per_second: number | null;
  timestamp: string;
}

export interface SettingsResponse {
  monitor_interval_ms: number;
  webcam_enabled: boolean;
  llm_verification_enabled: boolean;
  inference_backend: InferenceBackend;
  model_path: string;
  context_window: number;
  max_tokens: number;
  temperature: number;
  threads: number;
  enabled_data_types: SensitiveDataType[];
  risk_threshold: RiskLevel;
  theme: string;
  notifications_enabled: boolean;
  auto_blur_on_critical: boolean;
  history_retention_days: number;
}

export type SettingsUpdateRequest = Partial<SettingsResponse>;

export interface MonitorActionResponse {
  state: MonitorState;
}

export interface DetectTextRequest {
  text: string;
  use_llm_verification: boolean;
}

export interface MatchResponse {
  data_type: SensitiveDataType;
  value_redacted: string;
  start: number;
  end: number;
  confidence: number;
  detector_name: string;
}

export interface DetectionResponse {
  id: string;
  created_at: string;
  source: MonitorSource;
  matches: MatchResponse[];
  raw_text_excerpt: string;
  risk_level: RiskLevel;
  confidence: number;
  suggested_action: SuggestedAction;
  llm_verified: boolean;
  llm_reasoning: string | null;
  monitor_ref: string | null;
}

export interface HistoryListResponse {
  items: DetectionResponse[];
  total: number;
  limit: number;
  offset: number;
}

export interface ErrorResponse {
  detail: string;
}

export interface WsEvent<T = unknown> {
  type: EventType;
  payload: T;
}

export const RISK_ORDER: RiskLevel[] = ["safe", "low", "medium", "high", "critical"];

export const DATA_TYPE_LABELS: Record<SensitiveDataType, string> = {
  email: "Email Address",
  password: "Password",
  credit_card: "Credit Card",
  phone_number: "Phone Number",
  api_key: "API Key",
  aws_key: "AWS Access Key",
  azure_key: "Azure Key",
  jwt: "JWT Token",
  oauth_token: "OAuth Token",
  private_key: "Private Key",
  ssh_key: "SSH Key",
  ip_address: "IP Address",
  passport_number: "Passport Number",
  national_id: "National ID",
  driving_license: "Driving License",
  bank_account: "Bank Account",
  iban: "IBAN",
  crypto_wallet: "Crypto Wallet",
  personal_name: "Personal Name",
  medical_info: "Medical Information",
  source_code_secret: "Source Code Secret",
};
