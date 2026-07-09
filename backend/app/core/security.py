"""Local-only security primitives: strict headers, rate limiting, input validation.

EdgeGuard runs entirely offline. There is no cloud call anywhere in this
codebase; this module hardens the local HTTP surface against the realistic
local threats (a malicious page in the user's browser hitting the loopback
API, a malformed payload, a runaway client hammering the WebSocket).
"""

from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

MAX_TEXT_INPUT_LENGTH = 20_000
MAX_IMAGE_BYTES = 15 * 1024 * 1024  # 15 MB


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attaches a strict CSP and standard hardening headers to every response.

    Because the UI is served separately (Next.js dev/prod server) and this API
    only ever talks to `localhost`, the CSP intentionally has no external
    `connect-src`/`img-src` entries -- there is nothing off-device to allow.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "connect-src 'self' ws://localhost:* http://localhost:* ws://127.0.0.1:* http://127.0.0.1:*; "
            "img-src 'self' data: blob:; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "frame-ancestors 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
        response.headers["X-EdgeGuard-Telemetry"] = "disabled"
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple sliding-window in-memory rate limiter, keyed by client IP.

    Sufficient for a single-user local application; deliberately avoids
    pulling in Redis or any external dependency for what is a loopback-only
    service.
    """

    def __init__(self, app, requests_per_minute: int | None = None) -> None:
        super().__init__(app)
        settings = get_settings()
        self.limit = requests_per_minute or settings.rate_limit_requests_per_minute
        self.window_seconds = 60.0
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path.startswith("/ws/"):
            return await call_next(request)

        client_key = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window = self._hits[client_key]

        while window and now - window[0] > self.window_seconds:
            window.popleft()

        if len(window) >= self.limit:
            logger.warning("Rate limit exceeded for %s", client_key)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please slow down.",
            )

        window.append(now)
        return await call_next(request)


def validate_text_input(text: str) -> str:
    """Reject empty or oversized text payloads before they reach the detection pipeline."""
    if not text or not text.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Text must not be empty."
        )
    if len(text) > MAX_TEXT_INPUT_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Text exceeds maximum length of {MAX_TEXT_INPUT_LENGTH} characters.",
        )
    return text


def validate_image_bytes(data: bytes) -> bytes:
    """Reject empty or oversized image payloads before they reach OpenCV/OCR."""
    if not data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Image payload is empty."
        )
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image exceeds maximum size of {MAX_IMAGE_BYTES} bytes.",
        )
    return data


async def verify_local_api_key(request: Request) -> None:
    """Optional shared-secret check for the local API.

    Disabled unless `EDGEGUARD_API_KEY` is set, since a single-user localhost
    tool does not require auth by default -- but the hook exists for users who
    expose the port on a shared machine.
    """
    settings = get_settings()
    if not settings.api_key:
        return
    provided = request.headers.get("X-API-Key")
    if provided != settings.api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing API key.")
