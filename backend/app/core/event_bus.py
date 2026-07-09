"""A tiny asyncio-native pub/sub event bus.

This decouples services from each other and from delivery mechanisms (REST
responses, WebSocket broadcasts). Services publish domain events; the API
layer subscribes to forward them to connected WebSocket clients. Nothing here
is aware of FastAPI, sockets, or HTTP -- it is pure asyncio.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from app.core.logging import get_logger
from app.domain.enums import EventType

logger = get_logger(__name__)

Handler = Callable[["Event"], Awaitable[None] | None]


@dataclass(slots=True)
class Event:
    """An envelope carrying a typed payload published on the bus."""

    type: EventType
    payload: dict[str, Any] = field(default_factory=dict)


class EventBus:
    """In-process publish/subscribe hub, safe for use across asyncio tasks.

    Handlers may be synchronous callables or coroutine functions; both are
    supported and exceptions raised by one subscriber never affect others.
    """

    def __init__(self) -> None:
        self._subscribers: dict[EventType, list[Handler]] = defaultdict(list)
        self._lock = asyncio.Lock()

    def subscribe(self, event_type: EventType, handler: Handler) -> Callable[[], None]:
        """Register `handler` for `event_type`. Returns an unsubscribe callback."""
        self._subscribers[event_type].append(handler)

        def unsubscribe() -> None:
            if handler in self._subscribers[event_type]:
                self._subscribers[event_type].remove(handler)

        return unsubscribe

    async def publish(self, event: Event) -> None:
        """Publish `event` to all current subscribers, isolating handler failures."""
        handlers = list(self._subscribers.get(event.type, ()))
        for handler in handlers:
            try:
                result = handler(event)
                if asyncio.iscoroutine(result):
                    await result
            except Exception:  # noqa: BLE001 - a bad subscriber must not break the bus
                logger.exception("Event handler failed for %s", event.type.value)

    def subscriber_count(self, event_type: EventType) -> int:
        return len(self._subscribers.get(event_type, ()))


_bus: EventBus | None = None


def get_event_bus() -> EventBus:
    """Return the process-wide `EventBus` singleton."""
    global _bus
    if _bus is None:
        _bus = EventBus()
    return _bus
