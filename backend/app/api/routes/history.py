"""GET /history, DELETE /history -- browse and clear persisted detection history."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_history_service
from app.api.schemas import HistoryListResponse, detection_to_response
from app.domain.enums import RiskLevel, SensitiveDataType
from app.services.history_service import HistoryService

router = APIRouter(tags=["history"])


@router.get("/history", response_model=HistoryListResponse, summary="List detection history")
async def get_history(
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    risk_level: RiskLevel | None = None,
    data_type: SensitiveDataType | None = None,
    history_service: HistoryService = Depends(get_history_service),
) -> HistoryListResponse:
    items = await history_service.list_detections(
        limit=limit, offset=offset, risk_level=risk_level, data_type=data_type
    )
    total = await history_service.count()
    return HistoryListResponse(
        items=[detection_to_response(d) for d in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.delete("/history", status_code=204, response_model=None, summary="Clear all detection history")
async def delete_history(
    history_service: HistoryService = Depends(get_history_service),
) -> None:
    await history_service.clear()
