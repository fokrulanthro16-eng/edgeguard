"""OCR Plugin built on `pytesseract` (a Python wrapper around the Tesseract engine).

Tesseract is chosen over a deep-learning OCR model because it runs
comfortably on constrained ARM devices (Raspberry Pi) with no GPU and no
additional multi-hundred-MB model download, while still offering solid
accuracy on the mostly-typeset text that appears on screens.

All Tesseract calls run on a small dedicated background thread pool (never
the asyncio event loop) so a slow OCR pass on a busy/high-res frame never
blocks WebSocket broadcasts, health checks, or other requests. The
continuous monitor loop uses `extract_text_if_changed`, which perceptually
hashes each frame and skips the (comparatively expensive) Tesseract call
entirely when the screen hasn't meaningfully changed since the last tick.
"""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from app.core.config import Settings
from app.core.logging import get_logger
from app.plugins.base import EnginePlugin
from app.utils.image_utils import frame_fingerprint, hamming_distance, preprocess_for_ocr
from app.utils.text_utils import clean_ocr_text

logger = get_logger(__name__)

_SIMILARITY_HAMMING_THRESHOLD = 3  # out of 64 bits for the default 8x8 fingerprint


class OcrService(EnginePlugin):
    """OCR Plugin: extracts text from a captured frame via Tesseract OCR."""

    name = "ocr_plugin"

    def __init__(self, settings: Settings) -> None:
        self._language = settings.ocr_language
        self._max_chars = settings.max_ocr_text_chars
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="edgeguard-ocr")
        self._last_fingerprint: int | None = None

    async def extract_text(self, frame: np.ndarray) -> str:
        """Run OCR on `frame` and return cleaned, length-bounded text.

        Always performs a fresh Tesseract pass -- used by the on-demand
        `/detect/image` endpoint, where a caller-supplied image should never
        be silently skipped as a "duplicate" of some earlier frame.
        """
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self._executor, self._extract_sync, frame)

    async def extract_text_if_changed(self, frame: np.ndarray) -> str | None:
        """Frame-diff-gated OCR for the continuous monitor loop.

        Returns `None` (skip this tick) when `frame` is perceptually
        near-identical to the last frame that was actually OCR'd, avoiding a
        redundant, comparatively expensive Tesseract call on a static screen.
        """
        loop = asyncio.get_running_loop()
        fingerprint = await loop.run_in_executor(self._executor, frame_fingerprint, frame)
        if self._last_fingerprint is not None and (
            hamming_distance(fingerprint, self._last_fingerprint) <= _SIMILARITY_HAMMING_THRESHOLD
        ):
            return None
        self._last_fingerprint = fingerprint
        return await loop.run_in_executor(self._executor, self._extract_sync, frame)

    def _extract_sync(self, frame: np.ndarray) -> str:
        import pytesseract

        processed = preprocess_for_ocr(frame)
        raw_text = pytesseract.image_to_string(processed, lang=self._language, config="--psm 6")
        cleaned = clean_ocr_text(raw_text)
        return cleaned[: self._max_chars]

    async def is_available(self) -> bool:
        """Check whether the Tesseract binary is installed and reachable on PATH."""
        try:
            import pytesseract

            loop = asyncio.get_running_loop()
            await loop.run_in_executor(self._executor, pytesseract.get_tesseract_version)
            return True
        except Exception:  # noqa: BLE001
            logger.warning("Tesseract OCR engine not found on PATH; screen text extraction is disabled.")
            return False

    def shutdown(self) -> None:
        """Release the OCR thread pool. Safe to call multiple times."""
        self._executor.shutdown(wait=False, cancel_futures=True)
