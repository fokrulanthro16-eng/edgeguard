"""Webcam monitoring service. Disabled by default; the user must explicitly
opt in via `POST /settings` (`webcam_enabled: true`).

Rather than bundling a multi-hundred-MB object-detection model (which would
be a poor fit for a Raspberry Pi), document presence is detected with a
classic OpenCV contour-based heuristic: sustained large rectangular contours
in-frame strongly correlate with a sheet of paper or ID card being held up to
the camera. This keeps the entire webcam pipeline dependency-light and fast
enough to run on CPU-only ARM boards.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import numpy as np

from app.core.logging import get_logger

if TYPE_CHECKING:
    import cv2

logger = get_logger(__name__)

_MIN_DOCUMENT_AREA_RATIO = 0.15


class WebcamService:
    """Captures frames from the default webcam and detects document-like regions."""

    def __init__(self, device_index: int = 0) -> None:
        self._device_index = device_index
        self._capture: cv2.VideoCapture | None = None
        self._enabled = False

    @property
    def enabled(self) -> bool:
        return self._enabled

    async def start(self) -> bool:
        """Open the webcam device. Returns False if no camera is available."""
        return await asyncio.to_thread(self._start_sync)

    def _start_sync(self) -> bool:
        import cv2

        self._capture = cv2.VideoCapture(self._device_index)
        self._enabled = self._capture.isOpened()
        if not self._enabled:
            logger.warning("No webcam detected at device index %s", self._device_index)
        return self._enabled

    async def is_available(self) -> bool:
        """Probe whether a camera device is present, without leaving it open.

        This is a cheap, best-effort check used only to populate the dashboard's
        "camera available" indicator; it does not affect whether monitoring is
        active, since the webcam remains opt-in and disabled by default.
        """
        if self._enabled:
            return True
        return await asyncio.to_thread(self._probe_sync)

    def _probe_sync(self) -> bool:
        import cv2

        capture = cv2.VideoCapture(self._device_index)
        try:
            return capture.isOpened()
        finally:
            capture.release()

    async def stop(self) -> None:
        await asyncio.to_thread(self._stop_sync)

    def _stop_sync(self) -> None:
        if self._capture is not None:
            self._capture.release()
        self._capture = None
        self._enabled = False

    async def capture_frame(self) -> np.ndarray | None:
        """Grab a single frame, or None if the webcam is unavailable/disabled."""
        if not self._enabled or self._capture is None:
            return None
        return await asyncio.to_thread(self._read_sync)

    def _read_sync(self) -> np.ndarray | None:
        if self._capture is None:
            return None
        ok, frame = self._capture.read()
        return frame if ok else None

    def detect_document_region(self, frame: np.ndarray) -> np.ndarray | None:
        """Return the cropped sub-image most likely to contain a physical document, or None.

        Looks for the largest roughly-quadrilateral contour occupying a
        significant fraction of the frame area -- a cheap proxy for "user is
        holding a document/ID up to the camera" without needing a trained model.
        """
        import cv2

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blurred, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

        frame_area = frame.shape[0] * frame.shape[1]
        best = None
        best_area = 0.0

        for contour in contours:
            perimeter = cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, 0.02 * perimeter, True)
            if len(approx) != 4:
                continue
            area = cv2.contourArea(approx)
            if area / frame_area < _MIN_DOCUMENT_AREA_RATIO:
                continue
            if area > best_area:
                best_area = area
                best = approx

        if best is None:
            return None

        x, y, w, h = cv2.boundingRect(best)
        return frame[y : y + h, x : x + w]
