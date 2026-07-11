"""Unit tests for the OCR Plugin's frame-diff gating and fingerprinting."""

from __future__ import annotations

import numpy as np
import pytest
from app.core.config import get_settings
from app.services.ocr_service import OcrService
from app.utils.image_utils import frame_fingerprint, hamming_distance


def _checkerboard(value: int = 200) -> np.ndarray:
    frame = np.zeros((32, 32, 3), dtype=np.uint8)
    frame[::2, ::2] = value
    return frame


def _half_bright(value: int = 200) -> np.ndarray:
    """A frame with a genuinely different spatial layout (top half bright, bottom
    half dark) rather than just a different overall brightness of the same shape."""
    frame = np.zeros((32, 32, 3), dtype=np.uint8)
    frame[:16, :] = value
    return frame


def test_identical_frames_have_zero_hamming_distance():
    frame = _checkerboard()
    assert hamming_distance(frame_fingerprint(frame), frame_fingerprint(frame)) == 0


def test_visually_different_frames_have_nonzero_hamming_distance():
    a = _checkerboard()
    b = _half_bright()
    assert hamming_distance(frame_fingerprint(a), frame_fingerprint(b)) > 0


@pytest.fixture
def ocr_service(monkeypatch) -> OcrService:
    service = OcrService(settings=get_settings())

    def fake_extract_sync(frame: np.ndarray) -> str:
        return f"text-for-mean-{int(frame.mean())}"

    monkeypatch.setattr(service, "_extract_sync", fake_extract_sync)
    return service


@pytest.mark.asyncio
async def test_extract_text_if_changed_runs_ocr_on_first_frame(ocr_service):
    text = await ocr_service.extract_text_if_changed(_checkerboard(200))
    assert text is not None


@pytest.mark.asyncio
async def test_extract_text_if_changed_skips_near_identical_frame(ocr_service):
    first = await ocr_service.extract_text_if_changed(_checkerboard(200))
    second = await ocr_service.extract_text_if_changed(_checkerboard(200))
    assert first is not None
    assert second is None


@pytest.mark.asyncio
async def test_extract_text_if_changed_reruns_ocr_after_frame_changes(ocr_service):
    first = await ocr_service.extract_text_if_changed(_checkerboard())
    second = await ocr_service.extract_text_if_changed(_half_bright())
    assert first is not None
    assert second is not None


@pytest.mark.asyncio
async def test_extract_text_always_runs_fresh_ocr_regardless_of_previous_frame(ocr_service):
    frame = _checkerboard(200)
    first = await ocr_service.extract_text(frame)
    second = await ocr_service.extract_text(frame)
    assert first == second
    assert first is not None


def test_shutdown_is_idempotent(ocr_service):
    ocr_service.shutdown()
    ocr_service.shutdown()
