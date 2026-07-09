"""Pydantic v2 request/response schemas for the REST and WebSocket API.

These are the only place raw HTTP payloads are validated and coerced into
domain types; route handlers translate between these DTOs and the
`app.domain.entities` dataclasses used by the service layer.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import (
    InferenceBackend,
    MonitorSource,
    MonitorState,
    RiskLevel,
    SensitiveDataType,
    SuggestedAction,
)


class HealthResponse(BaseModel):
    status: str = "ok"
    app_name: str
    version: str
    environment: str


class SystemStatsResponse(BaseModel):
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
    timestamp: datetime


class SettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    monitor_interval_ms: int
    webcam_enabled: bool
    llm_verification_enabled: bool
    inference_backend: InferenceBackend
    model_path: str
    context_window: int
    max_tokens: int
    temperature: float
    threads: int
    enabled_data_types: list[SensitiveDataType]
    risk_threshold: RiskLevel
    theme: str
    notifications_enabled: bool
    auto_blur_on_critical: bool
    history_retention_days: int


class SettingsUpdateRequest(BaseModel):
    monitor_interval_ms: int | None = Field(default=None, ge=100, le=5000)
    webcam_enabled: bool | None = None
    llm_verification_enabled: bool | None = None
    inference_backend: InferenceBackend | None = None
    model_path: str | None = None
    context_window: int | None = Field(default=None, ge=512, le=8192)
    max_tokens: int | None = Field(default=None, ge=16, le=2048)
    temperature: float | None = Field(default=None, ge=0.0, le=1.5)
    threads: int | None = Field(default=None, ge=1, le=64)
    enabled_data_types: list[SensitiveDataType] | None = None
    risk_threshold: RiskLevel | None = None
    theme: str | None = None
    notifications_enabled: bool | None = None
    auto_blur_on_critical: bool | None = None
    history_retention_days: int | None = Field(default=None, ge=1, le=365)


class MonitorActionResponse(BaseModel):
    state: MonitorState


class DetectTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)
    use_llm_verification: bool = True


class MatchResponse(BaseModel):
    data_type: SensitiveDataType
    value_redacted: str
    start: int
    end: int
    confidence: float
    detector_name: str


class DetectionResponse(BaseModel):
    id: str
    created_at: datetime
    source: MonitorSource
    matches: list[MatchResponse]
    raw_text_excerpt: str
    risk_level: RiskLevel
    confidence: float
    suggested_action: SuggestedAction
    llm_verified: bool
    llm_reasoning: str | None
    monitor_ref: str | None


class HistoryListResponse(BaseModel):
    items: list[DetectionResponse]
    total: int
    limit: int
    offset: int


class ErrorResponse(BaseModel):
    detail: str


def detection_to_response(detection) -> DetectionResponse:
    """Map a domain `Detection` entity to its API response DTO."""
    return DetectionResponse(
        id=detection.id,
        created_at=detection.created_at,
        source=detection.source,
        matches=[
            MatchResponse(
                data_type=m.data_type,
                value_redacted=m.redacted(),
                start=m.start,
                end=m.end,
                confidence=m.confidence,
                detector_name=m.detector_name,
            )
            for m in detection.matches
        ],
        raw_text_excerpt=detection.raw_text_excerpt,
        risk_level=detection.risk_level,
        confidence=detection.confidence,
        suggested_action=detection.suggested_action,
        llm_verified=detection.llm_verified,
        llm_reasoning=detection.llm_reasoning,
        monitor_ref=detection.monitor_ref,
    )
