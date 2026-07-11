"""Pydantic v2 request/response schemas for the REST and WebSocket API.

These are the only place raw HTTP payloads are validated and coerced into
domain types; route handlers translate between these DTOs and the
`app.domain.entities` dataclasses used by the service layer.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import (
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
    detection_engine_ready: bool
    ocr_available: bool
    screen_capture_available: bool
    camera_available: bool
    active_rules_count: int
    monitor_state: str
    uptime_seconds: float
    architecture: str
    timestamp: datetime


class CustomRuleSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str = Field(min_length=1, max_length=64)
    pattern: str = Field(min_length=1, max_length=500)
    enabled: bool = True
    confidence: float = Field(default=0.75, ge=0.0, le=1.0)


class SettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    monitor_interval_ms: int
    webcam_enabled: bool
    enabled_data_types: list[SensitiveDataType]
    custom_rules: list[CustomRuleSchema]
    allowlist_patterns: list[str]
    confidence_threshold: float
    history_enabled: bool
    risk_threshold: RiskLevel
    theme: str
    notifications_enabled: bool
    auto_blur_on_critical: bool
    history_retention_days: int
    detection_cooldown_seconds: float


class SettingsUpdateRequest(BaseModel):
    monitor_interval_ms: int | None = Field(default=None, ge=100, le=5000)
    webcam_enabled: bool | None = None
    enabled_data_types: list[SensitiveDataType] | None = None
    custom_rules: list[CustomRuleSchema] | None = None
    allowlist_patterns: list[str] | None = None
    confidence_threshold: float | None = Field(default=None, ge=0.0, le=1.0)
    history_enabled: bool | None = None
    risk_threshold: RiskLevel | None = None
    theme: str | None = None
    notifications_enabled: bool | None = None
    auto_blur_on_critical: bool | None = None
    history_retention_days: int | None = Field(default=None, ge=1, le=365)
    detection_cooldown_seconds: float | None = Field(default=None, ge=0.0, le=300.0)


class MonitorActionResponse(BaseModel):
    state: MonitorState


class DetectTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)


class MatchResponse(BaseModel):
    data_type: SensitiveDataType
    value_redacted: str
    start: int
    end: int
    confidence: float
    detector_name: str
    reason: str


class DetectionResponse(BaseModel):
    id: str
    created_at: datetime
    source: MonitorSource
    matches: list[MatchResponse]
    text_excerpt: str
    risk_level: RiskLevel
    confidence: float
    suggested_action: SuggestedAction
    reason: str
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
                reason=m.reason,
            )
            for m in detection.matches
        ],
        text_excerpt=detection.text_excerpt,
        risk_level=detection.risk_level,
        confidence=detection.confidence,
        suggested_action=detection.suggested_action,
        reason=detection.reason,
        monitor_ref=detection.monitor_ref,
    )
