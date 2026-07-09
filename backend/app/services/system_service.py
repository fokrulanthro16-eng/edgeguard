"""System service: exposes live host resource usage and inference engine status
for the `/system` endpoint and the dashboard's live stats panel."""

from __future__ import annotations

import platform
import time

from app.core.config import Settings
from app.domain.entities import SystemStats
from app.domain.enums import MonitorState
from app.services.llm_service import LlmService

_PROCESS_START = time.monotonic()


class SystemService:
    """Reports CPU/RAM usage (via `psutil`) plus model + architecture metadata."""

    def __init__(self, llm_service: LlmService, settings: Settings) -> None:
        self._llm_service = llm_service
        self._settings = settings

    def get_stats(self, monitor_state: MonitorState = MonitorState.STOPPED) -> SystemStats:
        import psutil

        vmem = psutil.virtual_memory()
        engine_status = self._llm_service.engine_status()

        return SystemStats(
            cpu_percent=psutil.cpu_percent(interval=None),
            ram_percent=vmem.percent,
            ram_used_mb=round((vmem.total - vmem.available) / (1024 * 1024), 1),
            ram_total_mb=round(vmem.total / (1024 * 1024), 1),
            model_loaded=engine_status.loaded,
            model_name=self._settings.default_model_filename if engine_status.loaded else None,
            backend=engine_status.backend,
            monitor_state=monitor_state.value,
            uptime_seconds=round(time.monotonic() - _PROCESS_START, 1),
            architecture=self.detect_architecture(),
            tokens_per_second=engine_status.tokens_per_second,
        )

    @staticmethod
    def detect_architecture() -> str:
        """Return a human-readable CPU architecture label (used to surface ARM-specific
        tips in the UI, e.g. recommending Q4_K_M quantization on Raspberry Pi)."""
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
