"""OCR service built on `pytesseract` (a Python wrapper around the Tesseract engine).

Tesseract is chosen over a deep-learning OCR model because it runs
comfortably on constrained ARM devices (Raspberry Pi) with no GPU and no
additional multi-hundred-MB model download, while still offering solid
accuracy on the mostly-typeset text that appears on screens.
"""

from __future__ import annotations

import asyncio

import numpy as np

from app.core.config import Settings
from app.core.logging import get_logger
from app.utils.image_utils import preprocess_for_ocr
from app.utils.text_utils import clean_ocr_text

logger = get_logger(__name__)


class OcrService:
    """Extracts text from a captured frame via Tesseract OCR."""

    def __init__(self, settings: Settings) -> None:
        self._language = settings.ocr_language
        self._max_chars = settings.max_ocr_text_chars

    async def extract_text(self, frame: np.ndarray) -> str:
        """Run OCR on `frame` and return cleaned, length-bounded text."""
        return await asyncio.to_thread(self._extract_sync, frame)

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

            await asyncio.to_thread(pytesseract.get_tesseract_version)
            return True
        except Exception:  # noqa: BLE001
            logger.warning("Tesseract OCR engine not found on PATH; screen text extraction is disabled.")
            return False
