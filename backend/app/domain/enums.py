"""Domain enumerations shared across EdgeGuard's services, detectors, and API schemas."""

from enum import StrEnum


class RiskLevel(StrEnum):
    """Severity classification assigned to a detection or aggregate scan result."""

    SAFE = "safe"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SensitiveDataType(StrEnum):
    """All categories of sensitive information EdgeGuard is capable of recognizing."""

    EMAIL = "email"
    PASSWORD = "password"
    CREDIT_CARD = "credit_card"
    PHONE_NUMBER = "phone_number"
    API_KEY = "api_key"
    AWS_KEY = "aws_key"
    AZURE_KEY = "azure_key"
    JWT = "jwt"
    OAUTH_TOKEN = "oauth_token"
    PRIVATE_KEY = "private_key"
    SSH_KEY = "ssh_key"
    IP_ADDRESS = "ip_address"
    PASSPORT_NUMBER = "passport_number"
    NATIONAL_ID = "national_id"
    DRIVING_LICENSE = "driving_license"
    BANK_ACCOUNT = "bank_account"
    IBAN = "iban"
    CRYPTO_WALLET = "crypto_wallet"
    PERSONAL_NAME = "personal_name"
    MEDICAL_INFO = "medical_info"
    SOURCE_CODE_SECRET = "source_code_secret"


class SuggestedAction(StrEnum):
    """Remediation action recommended to the user after a detection."""

    NONE = "none"
    BLUR_SCREEN = "blur_screen"
    NOTIFY_USER = "notify_user"
    LOCK_SCREEN = "lock_screen"
    CLOSE_APPLICATION = "close_application"


class MonitorSource(StrEnum):
    """Origin of the frame that was analyzed."""

    SCREEN = "screen"
    WEBCAM = "webcam"
    MANUAL = "manual"


class MonitorState(StrEnum):
    """Lifecycle state of the background monitoring loop."""

    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    ERROR = "error"


class InferenceBackend(StrEnum):
    """Supported local LLM inference backends."""

    LLAMA_CPP = "llama_cpp"
    EXECUTORCH = "executorch"
    NONE = "none"


class EventType(StrEnum):
    """Event bus topic identifiers."""

    DETECTION_CREATED = "detection.created"
    MONITOR_STARTED = "monitor.started"
    MONITOR_STOPPED = "monitor.stopped"
    MONITOR_ERROR = "monitor.error"
    SETTINGS_UPDATED = "settings.updated"
    SYSTEM_STATS_UPDATED = "system.stats_updated"
    MODEL_LOADED = "model.loaded"
    MODEL_LOAD_FAILED = "model.load_failed"
