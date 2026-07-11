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
  | "google_api_key"
  | "github_token"
  | "jwt"
  | "oauth_token"
  | "bearer_token"
  | "private_key"
  | "ssh_key"
  | "ip_address"
  | "mac_address"
  | "passport_number"
  | "national_id"
  | "driving_license"
  | "bank_account"
  | "iban"
  | "crypto_wallet"
  | "personal_name"
  | "medical_info"
  | "source_code_secret"
  | "db_connection_string"
  | "env_secret"
  | "url_with_secret"
  | "authorization_header"
  | "sensitive_filename"
  | "custom";

export type SuggestedAction =
  | "none"
  | "blur_screen"
  | "notify_user"
  | "lock_screen"
  | "close_application";

export type MonitorSource = "screen" | "webcam" | "manual";

export type MonitorState = "stopped" | "starting" | "running" | "stopping" | "error";

export type EventType =
  | "detection.created"
  | "monitor.started"
  | "monitor.stopped"
  | "monitor.error"
  | "settings.updated"
  | "system.stats_updated";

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
  detection_engine_ready: boolean;
  ocr_available: boolean;
  screen_capture_available: boolean;
  camera_available: boolean;
  active_rules_count: number;
  monitor_state: string;
  uptime_seconds: number;
  architecture: string;
  timestamp: string;
}

export interface CustomRule {
  name: string;
  pattern: string;
  enabled: boolean;
  confidence: number;
}

export interface SettingsResponse {
  monitor_interval_ms: number;
  webcam_enabled: boolean;
  enabled_data_types: SensitiveDataType[];
  custom_rules: CustomRule[];
  allowlist_patterns: string[];
  confidence_threshold: number;
  history_enabled: boolean;
  risk_threshold: RiskLevel;
  theme: string;
  notifications_enabled: boolean;
  auto_blur_on_critical: boolean;
  history_retention_days: number;
  detection_cooldown_seconds: number;
}

export type SettingsUpdateRequest = Partial<SettingsResponse>;

export interface MonitorActionResponse {
  state: MonitorState;
}

export interface DetectTextRequest {
  text: string;
}

export interface MatchResponse {
  data_type: SensitiveDataType;
  value_redacted: string;
  start: number;
  end: number;
  confidence: number;
  detector_name: string;
  reason: string;
}

export interface DetectionResponse {
  id: string;
  created_at: string;
  source: MonitorSource;
  matches: MatchResponse[];
  text_excerpt: string;
  risk_level: RiskLevel;
  confidence: number;
  suggested_action: SuggestedAction;
  reason: string;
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
  google_api_key: "Google API Key",
  github_token: "GitHub Token",
  jwt: "JWT Token",
  oauth_token: "OAuth Token",
  bearer_token: "Bearer Token",
  private_key: "Private Key",
  ssh_key: "SSH Key",
  ip_address: "IP Address",
  mac_address: "MAC Address",
  passport_number: "Passport Number",
  national_id: "National ID",
  driving_license: "Driving License",
  bank_account: "Bank Account",
  iban: "IBAN",
  crypto_wallet: "Crypto Wallet",
  personal_name: "Personal Name",
  medical_info: "Medical Information",
  source_code_secret: "Source Code Secret",
  db_connection_string: "Database Connection String",
  env_secret: "Environment Secret",
  url_with_secret: "URL with Embedded Secret",
  authorization_header: "Authorization Header",
  sensitive_filename: "Sensitive Filename",
  custom: "Custom Rule Match",
};
