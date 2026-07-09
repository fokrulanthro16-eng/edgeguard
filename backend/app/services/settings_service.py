"""Application settings service: the single source of truth for live `AppSettings`,
kept in memory and synced to disk via `SettingsRepository`."""

from __future__ import annotations

import asyncio
from dataclasses import replace
from typing import Any

from app.core.event_bus import Event, EventBus
from app.domain.entities import AppSettings
from app.domain.enums import EventType
from app.repositories.settings_repository import SettingsRepository


class SettingsService:
    """Holds the current `AppSettings` in memory, guarded by an asyncio lock."""

    def __init__(self, repository: SettingsRepository, event_bus: EventBus) -> None:
        self._repository = repository
        self._event_bus = event_bus
        self._settings = AppSettings()
        self._lock = asyncio.Lock()

    async def load(self) -> AppSettings:
        async with self._lock:
            self._settings = self._repository.load()
            return self._settings

    async def get(self) -> AppSettings:
        async with self._lock:
            return self._settings

    async def update(self, **changes: Any) -> AppSettings:
        """Apply a partial update to settings, persist it, and broadcast the change."""
        async with self._lock:
            self._settings = replace(self._settings, **changes)
            self._repository.save(self._settings)
            updated = self._settings

        await self._event_bus.publish(Event(type=EventType.SETTINGS_UPDATED, payload={"settings": updated}))
        return updated
