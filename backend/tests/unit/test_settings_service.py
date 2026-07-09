"""Unit tests for `SettingsService` + `SettingsRepository` persistence round-trip."""

from __future__ import annotations

import pytest
from app.core.event_bus import EventBus
from app.domain.enums import EventType, RiskLevel
from app.repositories.settings_repository import SettingsRepository
from app.services.settings_service import SettingsService


@pytest.fixture
def settings_service(tmp_path):
    repo = SettingsRepository(path=tmp_path / "settings.json")
    return SettingsService(repository=repo, event_bus=EventBus())


async def test_get_returns_defaults_before_load(settings_service):
    settings = await settings_service.get()
    assert settings.monitor_interval_ms == 500


async def test_update_persists_change(settings_service, tmp_path):
    await settings_service.update(monitor_interval_ms=1000)
    reloaded = await settings_service.load()
    assert reloaded.monitor_interval_ms == 1000


async def test_update_publishes_settings_updated_event(settings_service):
    received = []
    settings_service._event_bus.subscribe(EventType.SETTINGS_UPDATED, lambda e: received.append(e))
    await settings_service.update(risk_threshold=RiskLevel.HIGH)
    assert len(received) == 1


async def test_load_falls_back_to_defaults_on_missing_file(tmp_path):
    repo = SettingsRepository(path=tmp_path / "does_not_exist.json")
    service = SettingsService(repository=repo, event_bus=EventBus())
    settings = await service.load()
    assert settings.theme == "dark"


async def test_load_falls_back_to_defaults_on_corrupt_file(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("{not valid json", encoding="utf-8")
    repo = SettingsRepository(path=path)
    service = SettingsService(repository=repo, event_bus=EventBus())
    settings = await service.load()
    assert settings.monitor_interval_ms == 500
