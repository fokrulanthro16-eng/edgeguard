"""JSON-file-backed persistence for `AppSettings`.

A single local JSON file is sufficient here -- settings are small, read
rarely (once at startup, then on every `PATCH /settings`), and a full
database would be overkill for a single-user local application.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from app.core.logging import get_logger
from app.domain.entities import AppSettings
from app.domain.enums import InferenceBackend, RiskLevel, SensitiveDataType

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
    data = asdict(settings)
    data["inference_backend"] = settings.inference_backend.value
    data["risk_threshold"] = settings.risk_threshold.value
    data["enabled_data_types"] = [t.value for t in settings.enabled_data_types]
    return data


def _deserialize(raw: dict) -> AppSettings:
    defaults = AppSettings()
    return AppSettings(
        monitor_interval_ms=raw.get("monitor_interval_ms", defaults.monitor_interval_ms),
        webcam_enabled=raw.get("webcam_enabled", defaults.webcam_enabled),
        llm_verification_enabled=raw.get("llm_verification_enabled", defaults.llm_verification_enabled),
        inference_backend=InferenceBackend(raw.get("inference_backend", defaults.inference_backend.value)),
        model_path=raw.get("model_path", defaults.model_path),
        context_window=raw.get("context_window", defaults.context_window),
        max_tokens=raw.get("max_tokens", defaults.max_tokens),
        temperature=raw.get("temperature", defaults.temperature),
        threads=raw.get("threads", defaults.threads),
        enabled_data_types=[SensitiveDataType(t) for t in raw.get("enabled_data_types", [])]
        or list(SensitiveDataType),
        risk_threshold=RiskLevel(raw.get("risk_threshold", defaults.risk_threshold.value)),
        theme=raw.get("theme", defaults.theme),
        notifications_enabled=raw.get("notifications_enabled", defaults.notifications_enabled),
        auto_blur_on_critical=raw.get("auto_blur_on_critical", defaults.auto_blur_on_critical),
        history_retention_days=raw.get("history_retention_days", defaults.history_retention_days),
    )
