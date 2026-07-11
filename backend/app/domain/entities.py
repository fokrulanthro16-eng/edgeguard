"""Core domain entities for EdgeGuard.

These are plain, framework-agnostic dataclasses that represent the business
concepts of the system (a detection, a scan result, a settings profile, ...).
They are intentionally decoupled from Pydantic/FastAPI so the domain layer has
zero dependency on the delivery mechanism (hexagonal architecture: the domain
is the innermost ring and knows nothing about HTTP, OCR libraries, or any
other adapter that surrounds it).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.domain.enums import (
    MonitorSource,
    RiskLevel,
    SensitiveDataType,
    SuggestedAction,
)


def _now() -> datetime:
    """Return a timezone-aware UTC timestamp (avoids naive-datetime bugs)."""
    return datetime.now(UTC)


def _uuid() -> str:
    return str(uuid.uuid4())


@dataclass(slots=True)
class Match:
    """A single sensitive-data match found by a detector within a text span."""

    data_type: SensitiveDataType
    value: str
    start: int
    end: int
    detector_name: str
    confidence: float = 1.0
    reason: str = ""

    def redacted(self, visible_chars: int = 2) -> str:
        """Return the match value with all but the edges masked for safe logging/UI display."""
        if len(self.value) <= visible_chars * 2:
            return "*" * len(self.value)
        return f"{self.value[:visible_chars]}{'*' * (len(self.value) - visible_chars * 2)}{self.value[-visible_chars:]}"


@dataclass(slots=True)
class Detection:
    """A fully-processed detection event produced by the deterministic detection engine."""

    id: str = field(default_factory=_uuid)
    created_at: datetime = field(default_factory=_now)
    source: MonitorSource = MonitorSource.SCREEN
    matches: list[Match] = field(default_factory=list)
    text_excerpt: str = ""
    risk_level: RiskLevel = RiskLevel.SAFE
    confidence: float = 0.0
    suggested_action: SuggestedAction = SuggestedAction.NONE
    reason: str = ""
    monitor_ref: str | None = None

    @property
    def data_types(self) -> list[SensitiveDataType]:
        """Distinct list of sensitive data types present in this detection."""
        seen: dict[SensitiveDataType, None] = {}
        for match in self.matches:
            seen.setdefault(match.data_type, None)
        return list(seen.keys())

    @property
    def is_sensitive(self) -> bool:
        return self.risk_level != RiskLevel.SAFE and len(self.matches) > 0


@dataclass(slots=True)
class ScanRequest:
    """Input to the detection pipeline: raw text (already OCR'd or user-submitted)."""

    text: str
    source: MonitorSource = MonitorSource.MANUAL
    monitor_ref: str | None = None


@dataclass(slots=True)
class CustomRule:
    """A user-defined regex rule that augments the built-in detection patterns."""

    name: str
    pattern: str
    enabled: bool = True
    confidence: float = 0.75


@dataclass(slots=True)
class AppSettings:
    """User-configurable runtime settings, persisted between sessions."""

    monitor_interval_ms: int = 500
    webcam_enabled: bool = False
    enabled_data_types: list[SensitiveDataType] = field(default_factory=lambda: list(SensitiveDataType))
    custom_rules: list[CustomRule] = field(default_factory=list)
    allowlist_patterns: list[str] = field(default_factory=list)
    confidence_threshold: float = 0.5
    history_enabled: bool = True
    risk_threshold: RiskLevel = RiskLevel.MEDIUM
    theme: str = "dark"
    notifications_enabled: bool = True
    auto_blur_on_critical: bool = True
    history_retention_days: int = 30
    detection_cooldown_seconds: float = 5.0


@dataclass(slots=True)
class SystemStats:
    """Live host resource + detection engine readiness metrics surfaced to the dashboard."""

    cpu_percent: float
    ram_percent: float
    ram_used_mb: float
    ram_total_mb: float
    detection_engine_ready: bool
    ocr_available: bool
    screen_capture_available: bool
    camera_available: bool
    active_rules_count: int
    monitor_state: str
    uptime_seconds: float
    architecture: str
    timestamp: datetime = field(default_factory=_now)
