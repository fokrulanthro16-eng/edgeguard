"""GET/POST /settings -- read and update user-configurable runtime settings."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_settings_service
from app.api.schemas import SettingsResponse, SettingsUpdateRequest
from app.domain.entities import CustomRule
from app.services.settings_service import SettingsService

router = APIRouter(tags=["settings"])


@router.get("/settings", response_model=SettingsResponse, summary="Get current settings")
async def get_settings_route(
    settings_service: SettingsService = Depends(get_settings_service),
) -> SettingsResponse:
    current = await settings_service.get()
    return SettingsResponse.model_validate(current)


@router.post("/settings", response_model=SettingsResponse, summary="Update settings")
async def update_settings_route(
    request: SettingsUpdateRequest,
    settings_service: SettingsService = Depends(get_settings_service),
) -> SettingsResponse:
    changes = request.model_dump(exclude_none=True)
    if "custom_rules" in changes:
        changes["custom_rules"] = [CustomRule(**rule) for rule in changes["custom_rules"]]
    updated = await settings_service.update(**changes)
    return SettingsResponse.model_validate(updated)
