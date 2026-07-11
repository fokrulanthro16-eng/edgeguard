"""System service: exposes live host resource usage and detection engine
readiness for the `/system` endpoint and the dashboard's live stats panel."""

from __future__ import annotations

import platform
import time

from app.core.config import Settings
from app.domain.entities import SystemStats
from app.domain.enums import MonitorState
from app.services.capture_service import ScreenCaptureService
from app.services.ocr_service import OcrService
from app.services.settings_service import SettingsService
from app.services.webcam_service import WebcamService

_PROCESS_START = time.monotonic()


class SystemService:
    """Reports CPU/RAM usage (via `psutil`) plus detection engine readiness and architecture metadata."""

    def __init__(
        self,
        ocr_service: OcrService,
        capture_service: ScreenCaptureService,
        webcam_service: WebcamService,
        settings_service: SettingsService,
        settings: Settings,
    ) -> None:
        self._ocr_service = ocr_service
        self._capture_service = capture_service
        self._webcam_service = webcam_service
        self._settings_service = settings_service
        self._settings = settings

    async def get_stats(self, monitor_state: MonitorState = MonitorState.STOPPED) -> SystemStats:
        import psutil

        vmem = psutil.virtual_memory()
        app_settings = await self._settings_service.get()
        ocr_available = await self._ocr_service.is_available()
        screen_capture_available = await self._capture_service.is_available()
        camera_available = await self._webcam_service.is_available() if app_settings.webcam_enabled else False
        active_rules_count = len(app_settings.enabled_data_types) + len(
            [rule for rule in app_settings.custom_rules if rule.enabled]
        )

        return SystemStats(
            cpu_percent=psutil.cpu_percent(interval=None),
            ram_percent=vmem.percent,
            ram_used_mb=round((vmem.total - vmem.available) / (1024 * 1024), 1),
            ram_total_mb=round(vmem.total / (1024 * 1024), 1),
            detection_engine_ready=True,
            ocr_available=ocr_available,
            screen_capture_available=screen_capture_available,
            camera_available=camera_available,
            active_rules_count=active_rules_count,
            monitor_state=monitor_state.value,
            uptime_seconds=round(time.monotonic() - _PROCESS_START, 1),
            architecture=self.detect_architecture(),
        )

    @staticmethod
    def detect_architecture() -> str:
        """Return a human-readable CPU architecture label (used to confirm ARM64/x64 support in the UI)."""
        machine = platform.machine().lower()
        if machine in ("arm64", "aarch64"):
            system = platform.system()
            if system == "Darwin":
                return "Apple Silicon (arm64)"
            return "ARM64 (aarch64)"
        if machine.startswith("arm"):
            return "ARM32"
        if machine in ("x86_64", "amd64"):
            return "x86_64"
        return machine or "unknown"
