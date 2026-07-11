"""Screen capture service, built on `mss` (a fast, cross-platform, dependency-light
screenshot library that works well on ARM Linux/macOS/Windows alike)."""

from __future__ import annotations

import asyncio

import numpy as np

from app.core.logging import get_logger
from app.utils.image_utils import bgra_to_bgr

logger = get_logger(__name__)


class ScreenCaptureService:
    """Captures the primary monitor as a numpy BGR array on demand."""

    def __init__(self, monitor_index: int = 1) -> None:
        self._monitor_index = monitor_index

    async def capture(self) -> np.ndarray:
        """Grab a single frame of the configured monitor.

        `mss` instances are not thread-safe across event loops, so a fresh
        instance is created per call and dispatched to a worker thread; the
        capture itself takes only a few milliseconds so this overhead is
        negligible next to the 500ms monitoring cadence.
        """
        return await asyncio.to_thread(self._capture_sync)

    def _capture_sync(self) -> np.ndarray:
        import mss

        with mss.mss() as sct:
            monitors = sct.monitors
            index = self._monitor_index if self._monitor_index < len(monitors) else 0
            raw = sct.grab(monitors[index])
            frame = np.array(raw)
            return bgra_to_bgr(frame)

    def list_monitors(self) -> list[dict]:
        import mss

        with mss.mss() as sct:
            return [
                {"index": i, "width": m["width"], "height": m["height"], "left": m["left"], "top": m["top"]}
                for i, m in enumerate(sct.monitors)
            ]

    async def is_available(self) -> bool:
        """Check whether screen capture is possible on this host (off the event loop)."""
        try:
            return await asyncio.to_thread(self._is_available_sync)
        except Exception:  # noqa: BLE001
            logger.warning("Screen capture is not available on this host.")
            return False

    def _is_available_sync(self) -> bool:
        import mss

        with mss.mss() as sct:
            return len(sct.monitors) > 0
