"""GET /system -- live host resource usage, detection engine readiness, and architecture info."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends

from app.api.deps import get_monitor_service, get_system_service
from app.api.schemas import SystemStatsResponse
from app.services.monitor_service import MonitorService
from app.services.system_service import SystemService

router = APIRouter(tags=["system"])


@router.get("/system", response_model=SystemStatsResponse, summary="Live system + detection engine stats")
async def get_system_stats(
    system_service: SystemService = Depends(get_system_service),
    monitor_service: MonitorService = Depends(get_monitor_service),
) -> SystemStatsResponse:
    stats = await system_service.get_stats(monitor_state=monitor_service.state)
    return SystemStatsResponse(**asdict(stats))
