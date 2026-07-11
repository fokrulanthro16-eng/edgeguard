"""Text normalization helpers used before OCR output enters the detection pipeline."""

from __future__ import annotations

import re

_MULTI_WHITESPACE_RE = re.compile(r"[ \t]{2,}")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
_NON_PRINTABLE_RE = re.compile(r"[^\x09\x0A\x0D\x20-\x7E -￿]")


def clean_ocr_text(raw: str) -> str:
    """Normalize raw Tesseract output: collapse whitespace, strip control characters."""
    text = _NON_PRINTABLE_RE.sub("", raw)
    text = _MULTI_WHITESPACE_RE.sub(" ", text)
    text = _MULTI_NEWLINE_RE.sub("\n\n", text)
    return text.strip()


def excerpt(text: str, max_chars: int = 240) -> str:
    """Return a bounded-length excerpt suitable for storing alongside a detection record."""
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rstrip() + "..."


def has_meaningful_content(text: str, min_chars: int = 3) -> bool:
    """Return False for OCR noise (empty, whitespace-only, or near-empty strings)."""
    return len(text.strip()) >= min_chars


def redact_spans(text: str, replacements: list[tuple[int, int, str]]) -> str:
    """Replace each (start, end) span in `text` with its corresponding redacted string.

    Used before any excerpt of scanned text is persisted or logged, so that a
    matched sensitive value never reaches disk in its raw form -- only the
    already-masked `Match.redacted()` string appears in the surrounding context.
    """
    result = text
    for start, end, replacement in sorted(replacements, key=lambda r: r[0], reverse=True):
        result = result[:start] + replacement + result[end:]
    return result
