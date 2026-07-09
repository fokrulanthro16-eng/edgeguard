"""LRU response cache keyed by the normalized input text.

The screen is often unchanged (or only trivially changed -- a blinking
cursor, a scrolling timestamp) between consecutive 500ms capture ticks.
Re-running a ~1-2 second LLM verification on effectively identical text
wastes battery and CPU. This cache short-circuits repeated verification
requests for text that was already verified recently.
"""

from __future__ import annotations

import hashlib
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class CacheEntry:
    value: dict[str, Any]
    created_at: float


class ResponseCache:
    """A tiny in-memory LRU + TTL cache. No disk or network I/O -- process-local only."""

    def __init__(self, max_entries: int = 256, ttl_seconds: float = 30.0) -> None:
        self.max_entries = max_entries
        self.ttl_seconds = ttl_seconds
        self._store: OrderedDict[str, CacheEntry] = OrderedDict()

    @staticmethod
    def _key(text: str) -> str:
        normalized = " ".join(text.split()).lower()
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    def get(self, text: str) -> dict[str, Any] | None:
        key = self._key(text)
        entry = self._store.get(key)
        if entry is None:
            return None
        if time.monotonic() - entry.created_at > self.ttl_seconds:
            del self._store[key]
            return None
        self._store.move_to_end(key)
        return entry.value

    def set(self, text: str, value: dict[str, Any]) -> None:
        key = self._key(text)
        self._store[key] = CacheEntry(value=value, created_at=time.monotonic())
        self._store.move_to_end(key)
        while len(self._store) > self.max_entries:
            self._store.popitem(last=False)

    def clear(self) -> None:
        self._store.clear()

    def __len__(self) -> int:
        return len(self._store)
