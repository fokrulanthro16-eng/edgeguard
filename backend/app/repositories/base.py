"""Repository pattern interfaces.

Repositories are the only components allowed to touch persistence
(filesystem, SQLite). Services depend on these abstractions, never on
`sqlite3` or `pathlib` directly, so storage can be swapped without touching
business logic.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class Repository[T](ABC):
    """Minimal CRUD contract shared by all repositories."""

    @abstractmethod
    def get(self, entity_id: str) -> T | None:
        raise NotImplementedError

    @abstractmethod
    def list(self, limit: int = 100, offset: int = 0) -> list[T]:
        raise NotImplementedError

    @abstractmethod
    def add(self, entity: T) -> None:
        raise NotImplementedError

    @abstractmethod
    def clear(self) -> None:
        raise NotImplementedError
