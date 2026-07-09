"""Detection service: the core orchestration point of EdgeGuard's AI pipeline.

Pipeline stages, in order:

1. Heuristic scan (`PiiDetector`) -- fast, deterministic, runs on every request.
2. Risk aggregation from heuristic matches alone.
3. Optional LLM verification (`LlmService`) -- only invoked when the heuristic
   stage found *something* and the user has verification enabled, since
   running a ~1-2s local LLM call on every one of thousands of clean frames
   would be wasteful.
4. Final risk level is the max of the heuristic and LLM assessments (a
   verifier can only escalate confidence, never silently suppress a
   structurally-confirmed match like a private key or AWS credential).
5. Persist to history and publish a `DETECTION_CREATED` event for the
   WebSocket layer to broadcast to connected clients.
"""

from __future__ import annotations

from app.core.event_bus import Event, EventBus
from app.core.logging import get_logger, redact
from app.detectors.base import Detector
from app.detectors.heuristics import max_risk, risk_level_for
from app.domain.entities import Detection, ScanRequest
from app.domain.enums import EventType, RiskLevel, SuggestedAction
from app.repositories.history_repository import HistoryRepository
from app.services.llm_service import LlmService
from app.services.settings_service import SettingsService
from app.utils.text_utils import excerpt

logger = get_logger(__name__)

_STRUCTURALLY_CONFIRMED_MIN_CONFIDENCE = 0.85


class DetectionService:
    """Runs the full detect -> verify -> score -> persist -> notify pipeline."""

    def __init__(
        self,
        detector: Detector,
        llm_service: LlmService,
        history_repository: HistoryRepository,
        event_bus: EventBus,
        settings_service: SettingsService,
    ) -> None:
        self._detector = detector
        self._llm_service = llm_service
        self._history_repository = history_repository
        self._event_bus = event_bus
        self._settings_service = settings_service

    async def scan(self, request: ScanRequest) -> Detection:
        """Run the full pipeline over `request.text` and return the resulting `Detection`."""
        settings = await self._settings_service.get()

        matches = self._detector.detect(request.text)
        heuristic_risk = max_risk([risk_level_for(m.data_type, m.confidence) for m in matches])
        heuristic_confidence = max((m.confidence for m in matches), default=0.0)

        llm_verified = False
        llm_reasoning: str | None = None
        final_risk = heuristic_risk
        final_confidence = heuristic_confidence
        suggested_action = _default_action(heuristic_risk)

        should_verify = (
            request.use_llm_verification
            and settings.llm_verification_enabled
            and self._llm_service.is_ready
            and bool(matches)
        )

        if should_verify:
            result = await self._llm_service.verify_text(request.text)
            llm_verified = True
            llm_reasoning = result.reasoning
            llm_risk = (
                RiskLevel(result.risk_level)
                if result.risk_level in RiskLevel._value2member_map_
                else heuristic_risk
            )
            final_risk = max_risk([heuristic_risk, llm_risk])
            final_confidence = max(heuristic_confidence, result.confidence)
            suggested_action = (
                SuggestedAction(result.suggested_action)
                if result.suggested_action in SuggestedAction._value2member_map_
                else suggested_action
            )

        # A structurally-confirmed critical secret (private key, AWS key, Luhn-valid
        # card) must never be downgraded by an uncertain LLM opinion.
        if any(m.confidence >= _STRUCTURALLY_CONFIRMED_MIN_CONFIDENCE for m in matches):
            final_risk = max_risk([final_risk, heuristic_risk])

        detection = Detection(
            source=request.source,
            matches=matches,
            raw_text_excerpt=excerpt(request.text),
            risk_level=final_risk,
            confidence=final_confidence,
            suggested_action=suggested_action,
            llm_verified=llm_verified,
            llm_reasoning=llm_reasoning,
            monitor_ref=request.monitor_ref,
        )

        if detection.is_sensitive:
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


def _default_action(risk: RiskLevel) -> SuggestedAction:
    return {
        RiskLevel.SAFE: SuggestedAction.NONE,
        RiskLevel.LOW: SuggestedAction.NONE,
        RiskLevel.MEDIUM: SuggestedAction.NOTIFY_USER,
        RiskLevel.HIGH: SuggestedAction.NOTIFY_USER,
        RiskLevel.CRITICAL: SuggestedAction.BLUR_SCREEN,
    }[risk]
