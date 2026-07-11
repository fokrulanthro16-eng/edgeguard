"""Image preprocessing helpers shared by the capture, webcam, and OCR services.

Kept dependency-light and side-effect-free (pure functions over numpy arrays)
so they're trivially unit-testable without a display, camera, or GPU.
"""

from __future__ import annotations

import numpy as np


def to_grayscale(frame: np.ndarray) -> np.ndarray:
    """Convert a BGR/RGB frame to single-channel grayscale for faster, more accurate OCR."""
    import cv2

    if frame.ndim == 2:
        return frame
    channels = frame.shape[2]
    if channels == 4:
        return cv2.cvtColor(frame, cv2.COLOR_BGRA2GRAY)
    return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)


def adaptive_threshold(gray: np.ndarray) -> np.ndarray:
    """Binarize a grayscale image with adaptive thresholding to improve OCR accuracy
    on screenshots with varying background brightness (dark mode UIs, overlays, etc.)."""
    import cv2

    denoised = cv2.fastNlMeansDenoising(gray, h=7)
    return cv2.adaptiveThreshold(denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 10)


def resize_for_ocr(frame: np.ndarray, max_width: int = 1920) -> np.ndarray:
    """Downscale oversized frames (e.g. 4K/5K displays) to bound OCR latency,
    since Tesseract's runtime scales roughly linearly with pixel count."""
    import cv2

    height, width = frame.shape[:2]
    if width <= max_width:
        return frame
    scale = max_width / width
    return cv2.resize(frame, (int(width * scale), int(height * scale)), interpolation=cv2.INTER_AREA)


def preprocess_for_ocr(frame: np.ndarray) -> np.ndarray:
    """Full preprocessing pipeline: resize -> grayscale -> adaptive threshold."""
    resized = resize_for_ocr(frame)
    gray = to_grayscale(resized)
    return adaptive_threshold(gray)


def bgra_to_bgr(frame: np.ndarray) -> np.ndarray:
    """Drop the alpha channel captured by `mss` (which returns BGRA frames)."""
    if frame.ndim == 3 and frame.shape[2] == 4:
        return frame[:, :, :3]
    return frame


def frame_fingerprint(frame: np.ndarray, hash_size: int = 8) -> int:
    """Compute a cheap perceptual average-hash fingerprint for frame-diff gating.

    Downsamples to a `hash_size`x`hash_size` grayscale thumbnail and encodes
    which pixels are above the thumbnail's mean brightness as a single
    integer bitmask. Near-identical frames (e.g. an unchanged screen between
    monitoring ticks) produce identical or near-identical fingerprints, which
    lets the OCR plugin skip redundant Tesseract calls on a static screen.
    """
    import cv2

    gray = to_grayscale(frame)
    thumb = cv2.resize(gray, (hash_size, hash_size), interpolation=cv2.INTER_AREA)
    mean = thumb.mean()
    fingerprint = 0
    for value in thumb.flatten():
        fingerprint = (fingerprint << 1) | int(value > mean)
    return fingerprint


def hamming_distance(a: int, b: int) -> int:
    """Return the number of differing bits between two fingerprints."""
    return bin(a ^ b).count("1")
