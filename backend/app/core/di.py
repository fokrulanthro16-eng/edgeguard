"""Dependency-injection container.

EdgeGuard follows hexagonal architecture: domain + services form the core,
and adapters (OCR, screen/webcam capture, repositories) are injected as
interfaces so the core never imports a concrete infrastructure library
directly. This module is the composition root -- the one place that wires
concrete adapters into service constructors.

FastAPI route handlers pull dependencies from here via `Depends(...)`
functions defined in `app.api.deps`, which delegate to this container.
"""

from __future__ import annotations

import asyncio
import contextlib
from functools import lru_cache

from app.api.websocket_manager import WebSocketManager
from app.core.config import get_settings
from app.core.event_bus import Event, get_event_bus
from app.core.logging import get_logger
from app.detectors.pii_detector import PiiDetector
from app.repositories.history_repository import HistoryRepository
from app.repositories.settings_repository import SettingsRepository
from app.services.capture_service import ScreenCaptureService
from app.services.detection_service import DetectionService
from app.services.history_service import HistoryService
from app.services.monitor_service import MonitorService
from app.services.ocr_service import OcrService
from app.services.settings_service import SettingsService
from app.services.system_service import SystemService
from app.services.webcam_service import WebcamService

logger = get_logger(__name__)


class Container:
    """Lazily-constructed, process-wide singleton graph of services and adapters."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.event_bus = get_event_bus()

        # Repositories (persistence adapters)
        self.settings_repository = SettingsRepository(path=self.settings.settings_path)
        self.history_repository = HistoryRepository(db_path=self.settings.history_db_path)

        # Detectors (pure domain logic, no I/O, no model to load)
        self.pii_detector = PiiDetector()

        # Application services
        self.settings_service = SettingsService(repository=self.settings_repository, event_bus=self.event_bus)
        self.ocr_service = OcrService(settings=self.settings)
        self.capture_service = ScreenCaptureService()
        self.webcam_service = WebcamService()
        self.detection_service = DetectionService(
            detector=self.pii_detector,
            history_repository=self.history_repository,
            event_bus=self.event_bus,
            settings_service=self.settings_service,
        )
        self.history_service = HistoryService(repository=self.history_repository)
        self.system_service = SystemService(
            ocr_service=self.ocr_service,
            capture_service=self.capture_service,
            webcam_service=self.webcam_service,
            settings_service=self.settings_service,
            settings=self.settings,
        )
        self.monitor_service = MonitorService(
            capture_service=self.capture_service,
            webcam_service=self.webcam_service,
            ocr_service=self.ocr_service,
            detection_service=self.detection_service,
            settings_service=self.settings_service,
            event_bus=self.event_bus,
        )

        async def _risk_threshold_provider():
            current = await self.settings_service.get()
            return current.risk_threshold

        self.websocket_manager = WebSocketManager(
            event_bus=self.event_bus, risk_threshold_provider=_risk_threshold_provider
        )
        self._stats_broadcast_task: asyncio.Task | None = None
        self._history_prune_task: asyncio.Task | None = None

    async def startup(self) -> None:
        """Run once at process start: load persisted settings, subscribe the
        WebSocket bridge, and start the periodic stats broadcaster and history pruner."""
        await self.settings_service.load()
        self.websocket_manager.subscribe()
        self._stats_broadcast_task = asyncio.create_task(
            self._broadcast_stats_loop(), name="edgeguard-stats-broadcast"
        )
        self._history_prune_task = asyncio.create_task(
            self._prune_history_loop(), name="edgeguard-history-prune"
        )

    async def shutdown(self) -> None:
        """Gracefully release resources: stop monitoring loops and close the database."""
        for task in (self._stats_broadcast_task, self._history_prune_task):
            if task is not None:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task
        await self.monitor_service.stop()
        self.ocr_service.shutdown()
        self.history_repository.close()

    async def _broadcast_stats_loop(self, interval_seconds: float = 2.0) -> None:
        """Publish `SYSTEM_STATS_UPDATED` on a fixed cadence so the dashboard's
        CPU/RAM/detection-engine panel updates without the client having to poll REST."""
        from dataclasses import asdict

        from app.domain.enums import EventType

        while True:
            try:
                stats = await self.system_service.get_stats(monitor_state=self.monitor_service.state)
                await self.event_bus.publish(
                    Event(type=EventType.SYSTEM_STATS_UPDATED, payload={"stats": asdict(stats)})
                )
                await asyncio.sleep(interval_seconds)
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001
                await asyncio.sleep(interval_seconds)

    async def _prune_history_loop(self, interval_seconds: float = 3600.0) -> None:
        """Periodically delete history rows older than the configured retention
        window so on-disk storage doesn't grow without bound on a long-running install."""
        while True:
            try:
                settings = await self.settings_service.get()
                pruned = await self.history_service.prune(settings.history_retention_days)
                if pruned:
                    logger.info("Pruned %d history record(s) past retention window", pruned)
                await asyncio.sleep(interval_seconds)
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001
                await asyncio.sleep(interval_seconds)


@lru_cache
def get_container() -> Container:
    """Return the process-wide `Container` singleton."""
    return Container()
