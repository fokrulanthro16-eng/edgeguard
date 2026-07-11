"""History service: thin application-layer wrapper over `HistoryRepository`
that the API layer depends on (keeps repositories out of route handlers)."""

from __future__ import annotations

from datetime import UTC

from app.domain.entities import Detection
from app.domain.enums import RiskLevel, SensitiveDataType
from app.plugins.base import EnginePlugin
from app.repositories.history_repository import HistoryRepository


class HistoryService(EnginePlugin):
    """History Engine: persists and queries past detections."""

    name = "history_engine"

    def __init__(self, repository: HistoryRepository) -> None:
        self._repository = repository

    async def list_detections(
        self,
        limit: int = 100,
        offset: int = 0,
        risk_level: RiskLevel | None = None,
        data_type: SensitiveDataType | None = None,
    ) -> list[Detection]:
        return self._repository.list(limit=limit, offset=offset, risk_level=risk_level, data_type=data_type)

    async def count(self) -> int:
        return self._repository.count()

    async def clear(self) -> None:
        self._repository.clear()

    async def prune(self, retention_days: int) -> int:
        from datetime import datetime, timedelta

        cutoff = (datetime.now(UTC) - timedelta(days=retention_days)).isoformat()
        return self._repository.prune_older_than(cutoff)
