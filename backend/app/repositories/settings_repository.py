"""JSON-file-backed persistence for `AppSettings`.

A single local JSON file is sufficient here -- settings are small, read
rarely (once at startup, then on every `PATCH /settings`), and a full
database would be overkill for a single-user local application.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.core.logging import get_logger
from app.domain.entities import AppSettings, CustomRule
from app.domain.enums import RiskLevel, SensitiveDataType

logger = get_logger(__name__)


class SettingsRepository:
    """Reads and writes `AppSettings` to a local JSON file."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self) -> AppSettings:
        """Load settings from disk, falling back to defaults if missing or corrupt."""
        if not self._path.exists():
            return AppSettings()
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            return _deserialize(raw)
        except (json.JSONDecodeError, ValueError, KeyError):
            logger.exception("Failed to parse settings file at %s; using defaults", self._path)
            return AppSettings()

    def save(self, settings: AppSettings) -> None:
        """Persist `settings` to disk as pretty-printed JSON."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = _serialize(settings)
        self._path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _serialize(settings: AppSettings) -> dict:
    return {
        "monitor_interval_ms": settings.monitor_interval_ms,
        "webcam_enabled": settings.webcam_enabled,
        "enabled_data_types": [t.value for t in settings.enabled_data_types],
        "custom_rules": [
            {
                "name": rule.name,
                "pattern": rule.pattern,
                "enabled": rule.enabled,
                "confidence": rule.confidence,
            }
            for rule in settings.custom_rules
        ],
        "allowlist_patterns": list(settings.allowlist_patterns),
        "confidence_threshold": settings.confidence_threshold,
        "history_enabled": settings.history_enabled,
        "risk_threshold": settings.risk_threshold.value,
        "theme": settings.theme,
        "notifications_enabled": settings.notifications_enabled,
        "auto_blur_on_critical": settings.auto_blur_on_critical,
        "history_retention_days": settings.history_retention_days,
        "detection_cooldown_seconds": settings.detection_cooldown_seconds,
    }


def _deserialize(raw: dict) -> AppSettings:
    defaults = AppSettings()
    return AppSettings(
        monitor_interval_ms=raw.get("monitor_interval_ms", defaults.monitor_interval_ms),
        webcam_enabled=raw.get("webcam_enabled", defaults.webcam_enabled),
        enabled_data_types=[SensitiveDataType(t) for t in raw.get("enabled_data_types", [])]
        or list(SensitiveDataType),
        custom_rules=[
            CustomRule(
                name=rule.get("name", ""),
                pattern=rule.get("pattern", ""),
                enabled=rule.get("enabled", True),
                confidence=rule.get("confidence", 0.75),
            )
            for rule in raw.get("custom_rules", [])
        ],
        allowlist_patterns=list(raw.get("allowlist_patterns", [])),
        confidence_threshold=raw.get("confidence_threshold", defaults.confidence_threshold),
        history_enabled=raw.get("history_enabled", defaults.history_enabled),
        risk_threshold=RiskLevel(raw.get("risk_threshold", defaults.risk_threshold.value)),
        theme=raw.get("theme", defaults.theme),
        notifications_enabled=raw.get("notifications_enabled", defaults.notifications_enabled),
        auto_blur_on_critical=raw.get("auto_blur_on_critical", defaults.auto_blur_on_critical),
        history_retention_days=raw.get("history_retention_days", defaults.history_retention_days),
        detection_cooldown_seconds=raw.get("detection_cooldown_seconds", defaults.detection_cooldown_seconds),
    )
