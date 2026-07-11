"""Detection service: the pipeline orchestrator wiring the plugin-based privacy
engine together end to end.

Pipeline stages, in order:

1. Deterministic scan via the Core Engine (`PiiDetector`, `app.plugins.core_engine`)
   -- composes the Regex Engine, Entropy Engine, Validation Engine, and Rule
   Engine plugins, run entirely in-process with no network calls and no model
   to load. Live user settings (enabled categories, custom rules, allowlist
   patterns, confidence threshold) are read fresh on every call so changes
   made via `POST /settings` take effect immediately.
2. Risk aggregation from the matches found (Rule Engine's risk mapping).
3. Repeated-alert suppression: an identical set of matches seen again within
   `detection_cooldown_seconds` is not re-persisted or re-broadcast, so a
   sensitive string that stays on screen for several monitoring ticks in a
   row produces one alert rather than a flood of duplicates.
4. Persist to history via the History Engine (unless the user disabled
   history) and publish a `DETECTION_CREATED` event for the Notification
   Engine (`WebSocketManager`) to broadcast to connected clients.
"""

from __future__ import annotations

import time

from app.core.event_bus import Event, EventBus
from app.core.logging import get_logger, redact
from app.detectors.base import Detector
from app.detectors.heuristics import max_risk, risk_level_for
from app.domain.entities import Detection, Match, ScanRequest
from app.domain.enums import EventType, RiskLevel, SuggestedAction
from app.repositories.history_repository import HistoryRepository
from app.services.settings_service import SettingsService
from app.utils.text_utils import excerpt, redact_spans

logger = get_logger(__name__)


class DetectionService:
    """Runs the full detect -> score -> suppress -> persist -> notify pipeline."""

    def __init__(
        self,
        detector: Detector,
        history_repository: HistoryRepository,
        event_bus: EventBus,
        settings_service: SettingsService,
    ) -> None:
        self._detector = detector
        self._history_repository = history_repository
        self._event_bus = event_bus
        self._settings_service = settings_service
        self._last_signature: frozenset[tuple[str, str]] | None = None
        self._last_emitted_at: float = float("-inf")

    async def scan(self, request: ScanRequest) -> Detection:
        """Run the full pipeline over `request.text` and return the resulting `Detection`."""
        settings = await self._settings_service.get()

        matches = self._detector.detect(
            request.text,
            enabled_types=set(settings.enabled_data_types),
            custom_rules=settings.custom_rules,
            allowlist_patterns=settings.allowlist_patterns,
            confidence_threshold=settings.confidence_threshold,
        )
        risk = max_risk([risk_level_for(m.data_type, m.confidence) for m in matches])
        confidence = max((m.confidence for m in matches), default=0.0)

        redacted_text = redact_spans(request.text, [(m.start, m.end, m.redacted()) for m in matches])

        detection = Detection(
            source=request.source,
            matches=matches,
            text_excerpt=excerpt(redacted_text),
            risk_level=risk,
            confidence=confidence,
            suggested_action=_default_action(risk),
            reason=_summarize_reason(matches),
            monitor_ref=request.monitor_ref,
        )

        if detection.is_sensitive and not self._is_cooldown_suppressed(
            matches, settings.detection_cooldown_seconds
        ):
            if settings.history_enabled:
                self._history_repository.add(detection)
            logger.info(
                "Detection recorded: risk=%s types=%s excerpt=%s",
                detection.risk_level.value,
                [t.value for t in detection.data_types],
                redact(request.text),
            )
            await self._event_bus.publish(
                Event(type=EventType.DETECTION_CREATED, payload={"detection": detection})
            )

        return detection

    def _is_cooldown_suppressed(self, matches: list[Match], cooldown_seconds: float) -> bool:
        """Return True if this exact set of matches was already alerted on within the cooldown window."""
        signature = frozenset((m.data_type.value, m.redacted()) for m in matches)
        now = time.monotonic()
        elapsed = now - self._last_emitted_at
        if signature == self._last_signature and elapsed < cooldown_seconds:
            return True
        self._last_signature = signature
        self._last_emitted_at = now
        return False


def _summarize_reason(matches: list[Match]) -> str:
    if not matches:
        return "No sensitive data patterns detected."
    top = max(matches, key=lambda m: m.confidence)
    return top.reason or f"Matched {top.data_type.value.replace('_', ' ')} pattern"


def _default_action(risk: RiskLevel) -> SuggestedAction:
    return {
        RiskLevel.SAFE: SuggestedAction.NONE,
        RiskLevel.LOW: SuggestedAction.NONE,
        RiskLevel.MEDIUM: SuggestedAction.NOTIFY_USER,
        RiskLevel.HIGH: SuggestedAction.NOTIFY_USER,
        RiskLevel.CRITICAL: SuggestedAction.BLUR_SCREEN,
    }[risk]
