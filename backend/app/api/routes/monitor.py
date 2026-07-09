"""POST /monitor/start, POST /monitor/stop -- control the background monitoring loop.

These are the two endpoints behind the frontend's Huge Start Button / Huge
Stop Button.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_monitor_service
from app.api.schemas import MonitorActionResponse
from app.services.monitor_service import MonitorService

router = APIRouter(prefix="/monitor", tags=["monitor"])


@router.post("/start", response_model=MonitorActionResponse, summary="Start real-time monitoring")
async def start_monitor(
    monitor_service: MonitorService = Depends(get_monitor_service),
) -> MonitorActionResponse:
    state = await monitor_service.start()
    return MonitorActionResponse(state=state)


@router.post("/stop", response_model=MonitorActionResponse, summary="Stop real-time monitoring")
async def stop_monitor(
    monitor_service: MonitorService = Depends(get_monitor_service),
) -> MonitorActionResponse:
    state = await monitor_service.stop()
    return MonitorActionResponse(state=state)
