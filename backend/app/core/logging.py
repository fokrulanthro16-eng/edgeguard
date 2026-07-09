"""Structured, privacy-safe logging setup.

EdgeGuard's logs must never leak the sensitive content it detects. This module
configures a process-wide logger and exposes `sanitize_for_log` helpers that
calling code uses to redact values before they ever reach a log sink.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

from app.core.config import get_settings

_CONFIGURED = False


class _JsonFormatter(logging.Formatter):
    """Minimal dependency-free JSON log formatter."""

    def format(self, record: logging.LogRecord) -> str:
        import json

        payload: dict[str, Any] = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def configure_logging() -> None:
    """Idempotently configure the root logger according to application settings."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    settings = get_settings()
    root = logging.getLogger()
    root.setLevel(settings.log_level.upper())

    handler = logging.StreamHandler(stream=sys.stdout)
    if settings.log_json:
        handler.setFormatter(_JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                datefmt="%H:%M:%S",
            )
        )

    root.handlers.clear()
    root.addHandler(handler)

    # Silence noisy third-party loggers that could otherwise print frame/text content.
    for noisy in ("uvicorn.access", "PIL", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Return a named logger, ensuring global configuration has run first."""
    configure_logging()
    return logging.getLogger(name)


def redact(text: str, visible: int = 2, max_len: int = 40) -> str:
    """Redact a string for safe inclusion in logs: shows only the edges, truncates length.

    Used anywhere raw OCR text or detected sensitive values might otherwise be
    logged, so that enabling debug logging can never leak user data to disk.
    """
    if not text:
        return text
    truncated = text[:max_len]
    if len(truncated) <= visible * 2:
        body = "*" * len(truncated)
    else:
        body = f"{truncated[:visible]}{'*' * (len(truncated) - visible * 2)}{truncated[-visible:]}"
    suffix = "...(truncated)" if len(text) > max_len else ""
    return f"{body}{suffix}"
