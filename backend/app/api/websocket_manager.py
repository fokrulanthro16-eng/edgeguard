"""WebSocket connection registry + event-bus bridge.

Bridges the internal `EventBus` (asyncio pub/sub) to connected WebSocket
clients. Two logical channels are exposed:

* `events`  -- everything: system stats ticks, monitor state changes, model
              load status, and detections. Powers the live dashboard.
* `alerts`  -- only detections at/above the user's configured risk threshold.
              Powers a lightweight "just tell me when something's wrong"
              notification client.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field

from fastapi import WebSocket

from app.core.event_bus import Event, EventBus
from app.core.logging import get_logger
from app.domain.enums import EventType, RiskLevel
from app.plugins.base import EnginePlugin

logger = get_logger(__name__)

_RISK_ORDER = [RiskLevel.SAFE, RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL]


@dataclass
class ConnectionGroup:
    """A named set of active WebSocket connections, broadcastable as a unit."""

    name: str
    connections: set[WebSocket] = field(default_factory=set)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    async def add(self, ws: WebSocket) -> None:
        async with self._lock:
            self.connections.add(ws)

    async def remove(self, ws: WebSocket) -> None:
        async with self._lock:
            self.connections.discard(ws)

    async def broadcast(self, payload: dict) -> None:
        dead: list[WebSocket] = []
        for ws in list(self.connections):
            try:
                await ws.send_json(payload)
            except Exception:  # noqa: BLE001
                dead.append(ws)
        for ws in dead:
            await self.remove(ws)


class WebSocketManager(EnginePlugin):
    """Notification Engine: owns the `events`/`alerts` connection groups and
    subscribes them to the bus, delivering redacted alerts to WebSocket clients."""

    name = "notification_engine"

    def __init__(self, event_bus: EventBus, risk_threshold_provider) -> None:
        self.events = ConnectionGroup(name="events")
        self.alerts = ConnectionGroup(name="alerts")
        self._event_bus = event_bus
        self._risk_threshold_provider = risk_threshold_provider
        self._subscribed = False

    def subscribe(self) -> None:
        if self._subscribed:
            return
        for event_type in EventType:
            self._event_bus.subscribe(event_type, self._on_event)
        self._subscribed = True

    async def _on_event(self, event: Event) -> None:
        payload = _serialize_event(event)
        await self.events.broadcast(payload)

        if event.type == EventType.DETECTION_CREATED:
            detection = event.payload.get("detection")
            threshold = await self._risk_threshold_provider()
            if detection is not None and _RISK_ORDER.index(detection.risk_level) >= _RISK_ORDER.index(
                threshold
            ):
                await self.alerts.broadcast(payload)


def _serialize_event(event: Event) -> dict:
    """Convert an internal `Event` (which may carry dataclasses/enums/datetimes in its
    payload) into a plain JSON-safe dict via FastAPI's `jsonable_encoder`.

    `Detection` objects are routed through `detection_to_response()` first so
    that `Match.value` (the raw, unredacted sensitive string) never reaches a
    WebSocket client -- only `Match.redacted()` output does.
    """
    from fastapi.encoders import jsonable_encoder

    from app.api.schemas import detection_to_response
    from app.domain.entities import Detection

    payload = dict(event.payload)
    if isinstance(payload.get("detection"), Detection):
        payload["detection"] = detection_to_response(payload["detection"])

    return {"type": event.type.value, "payload": jsonable_encoder(payload)}
