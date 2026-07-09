"""Core domain entities for EdgeGuard.

These are plain, framework-agnostic dataclasses that represent the business
concepts of the system (a detection, a scan result, a settings profile, ...).
They are intentionally decoupled from Pydantic/FastAPI so the domain layer has
zero dependency on the delivery mechanism (hexagonal architecture: the domain
is the innermost ring and knows nothing about HTTP, OCR libraries, or the LLM
runtime that surround it).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.domain.enums import (
    InferenceBackend,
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

    def redacted(self, visible_chars: int = 2) -> str:
        """Return the match value with all but the edges masked for safe logging/UI display."""
        if len(self.value) <= visible_chars * 2:
            return "*" * len(self.value)
        return f"{self.value[:visible_chars]}{'*' * (len(self.value) - visible_chars * 2)}{self.value[-visible_chars:]}"


@dataclass(slots=True)
class Detection:
    """A fully-processed detection event: heuristic matches plus optional LLM verification."""

    id: str = field(default_factory=_uuid)
    created_at: datetime = field(default_factory=_now)
    source: MonitorSource = MonitorSource.SCREEN
    matches: list[Match] = field(default_factory=list)
    raw_text_excerpt: str = ""
    risk_level: RiskLevel = RiskLevel.SAFE
    confidence: float = 0.0
    suggested_action: SuggestedAction = SuggestedAction.NONE
    llm_verified: bool = False
    llm_reasoning: str | None = None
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
    use_llm_verification: bool = True
    monitor_ref: str | None = None


@dataclass(slots=True)
class AppSettings:
    """User-configurable runtime settings, persisted between sessions."""

    monitor_interval_ms: int = 500
    webcam_enabled: bool = False
    llm_verification_enabled: bool = True
    inference_backend: InferenceBackend = InferenceBackend.LLAMA_CPP
    model_path: str = "models/gemma-2b-it-q4_k_m.gguf"
    context_window: int = 2048
    max_tokens: int = 256
    temperature: float = 0.1
    threads: int = 4
    enabled_data_types: list[SensitiveDataType] = field(default_factory=lambda: list(SensitiveDataType))
    risk_threshold: RiskLevel = RiskLevel.MEDIUM
    theme: str = "dark"
    notifications_enabled: bool = True
    auto_blur_on_critical: bool = True
    history_retention_days: int = 30


@dataclass(slots=True)
class SystemStats:
    """Live host resource + model runtime metrics surfaced to the frontend dashboard."""

    cpu_percent: float
    ram_percent: float
    ram_used_mb: float
    ram_total_mb: float
    model_loaded: bool
    model_name: str | None
    backend: InferenceBackend
    monitor_state: str
    uptime_seconds: float
    architecture: str
    tokens_per_second: float | None = None
    timestamp: datetime = field(default_factory=_now)
