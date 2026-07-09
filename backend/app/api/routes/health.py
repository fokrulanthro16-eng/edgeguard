"""GET /health -- liveness probe. No auth, no dependencies beyond process state."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.schemas import HealthResponse
from app.core.config import get_settings

router = APIRouter(tags=["health"])

EDGEGUARD_VERSION = "0.1.0"


@router.get("/health", response_model=HealthResponse, summary="Liveness check")
async def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        version=EDGEGUARD_VERSION,
        environment=settings.environment,
    )
