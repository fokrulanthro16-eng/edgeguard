"""EdgeGuard FastAPI application entry point.

Run locally with:

    uvicorn app.main:app --host 127.0.0.1 --port 8000

Everything here executes on-device. There is no outbound network call
anywhere in this module or anything it imports -- CORS is scoped to the
local frontend origin, and the only network sockets ever opened are the
loopback HTTP/WebSocket server itself.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import detect, health, history, monitor, settings, system, websocket
from app.core.config import get_settings
from app.core.di import get_container
from app.core.logging import configure_logging, get_logger
from app.core.security import RateLimitMiddleware, SecurityHeadersMiddleware

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: build the DI container, start background tasks,
    and guarantee a clean shutdown of the monitor loop on exit."""
    logger.info("Starting EdgeGuard backend...")
    container = get_container()
    await container.startup()
    logger.info("EdgeGuard backend ready.")
    yield
    logger.info("Shutting down EdgeGuard backend...")
    await container.shutdown()
    logger.info("Shutdown complete.")


def create_app() -> FastAPI:
    app_settings = get_settings()

    app = FastAPI(
        title=app_settings.app_name,
        description="Privacy-first, fully offline screen-monitoring assistant that uses a "
        "deterministic, rule-based detection engine to catch sensitive information before it leaks. "
        "No AI model, no cloud calls -- everything runs on-device.",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if not app_settings.is_production else None,
        redoc_url=None,
    )

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware, requests_per_minute=app_settings.rate_limit_requests_per_minute)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "X-API-Key"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": "Invalid request payload.", "errors": exc.errors()},
        )

    app.include_router(health.router)
    app.include_router(system.router)
    app.include_router(settings.router)
    app.include_router(monitor.router)
    app.include_router(detect.router)
    app.include_router(history.router)
    app.include_router(websocket.router)

    return app


app = create_app()
