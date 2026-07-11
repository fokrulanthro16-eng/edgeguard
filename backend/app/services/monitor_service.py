"""Monitor service: the background asyncio loop that drives real-time screen
(and optional webcam) monitoring.

This is the "Huge Start Button" / "Huge Stop Button" made real: `start()` spins
up a self-contained asyncio task that repeatedly captures a frame, OCRs it
(skipping the OCR pass entirely when the frame is unchanged from the last
tick -- see `OcrService.extract_text_if_changed`), runs it through the
detection pipeline, and publishes results on the event bus every
`settings.monitor_interval_ms` (default 500ms). `stop()` cancels it cleanly.
Only one loop instance ever runs at a time.
"""

from __future__ import annotations

import asyncio
import contextlib

import numpy as np

from app.core.event_bus import Event, EventBus
from app.core.logging import get_logger
from app.domain.entities import ScanRequest
from app.domain.enums import EventType, MonitorSource, MonitorState
from app.services.capture_service import ScreenCaptureService
from app.services.detection_service import DetectionService
from app.services.ocr_service import OcrService
from app.services.settings_service import SettingsService
from app.services.webcam_service import WebcamService
from app.utils.text_utils import has_meaningful_content

logger = get_logger(__name__)


class MonitorService:
    """Owns the lifecycle of the background screen/webcam monitoring loop."""

    def __init__(
        self,
        capture_service: ScreenCaptureService,
        webcam_service: WebcamService,
        ocr_service: OcrService,
        detection_service: DetectionService,
        settings_service: SettingsService,
        event_bus: EventBus,
    ) -> None:
        self._capture_service = capture_service
        self._webcam_service = webcam_service
        self._ocr_service = ocr_service
        self._detection_service = detection_service
        self._settings_service = settings_service
        self._event_bus = event_bus

        self._task: asyncio.Task | None = None
        self._state = MonitorState.STOPPED
        self._tick_count = 0

    @property
    def state(self) -> MonitorState:
        return self._state

    async def start(self) -> MonitorState:
        """Start the monitoring loop if it isn't already running. Idempotent."""
        if self._state in (MonitorState.RUNNING, MonitorState.STARTING):
            return self._state

        self._state = MonitorState.STARTING
        settings = await self._settings_service.get()

        if settings.webcam_enabled:
            await self._webcam_service.start()

        self._task = asyncio.create_task(self._run_loop(), name="edgeguard-monitor-loop")
        self._state = MonitorState.RUNNING
        await self._event_bus.publish(Event(type=EventType.MONITOR_STARTED, payload={}))
        logger.info("Monitor loop started")
        return self._state

    async def stop(self) -> MonitorState:
        """Stop the monitoring loop if running. Idempotent and safe to call at shutdown."""
        if self._state in (MonitorState.STOPPED, MonitorState.STOPPING):
            return self._state

        self._state = MonitorState.STOPPING
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None

        await self._webcam_service.stop()
        self._state = MonitorState.STOPPED
        await self._event_bus.publish(Event(type=EventType.MONITOR_STOPPED, payload={}))
        logger.info("Monitor loop stopped")
        return self._state

    async def _run_loop(self) -> None:
        try:
            while True:
                settings = await self._settings_service.get()
                await self._tick(source=MonitorSource.SCREEN)
                if settings.webcam_enabled and self._webcam_service.enabled:
                    await self._tick(source=MonitorSource.WEBCAM)
                await asyncio.sleep(settings.monitor_interval_ms / 1000)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - the loop must never crash the process
            logger.exception("Monitor loop encountered an unexpected error")
            self._state = MonitorState.ERROR
            await self._event_bus.publish(
                Event(type=EventType.MONITOR_ERROR, payload={"message": "Monitor loop crashed"})
            )

    async def _tick(self, source: MonitorSource) -> None:
        self._tick_count += 1
        monitor_ref = f"tick-{self._tick_count}"

        try:
            frame: np.ndarray | None
            if source == MonitorSource.SCREEN:
                frame = await self._capture_service.capture()
            else:
                frame = await self._webcam_service.capture_frame()
                if frame is not None:
                    frame = self._webcam_service.detect_document_region(frame)

            if frame is None:
                return

            text = await self._ocr_service.extract_text_if_changed(frame)
            if text is None or not has_meaningful_content(text):
                return

            await self._detection_service.scan(ScanRequest(text=text, source=source, monitor_ref=monitor_ref))
        except Exception:  # noqa: BLE001 - one bad tick must not stop the loop
            logger.exception("Monitor tick failed for source=%s", source.value)
