"""WebSocket endpoints: /ws/events (everything) and /ws/alerts (risk-filtered).

Connections are purely server -> client push; any client message received is
ignored (reserved for a future ping/pong keep-alive), since the browser never
needs to send EdgeGuard anything over this channel.
"""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.di import get_container
from app.core.logging import get_logger

router = APIRouter(tags=["websocket"])
logger = get_logger(__name__)


@router.websocket("/ws/events")
async def ws_events(websocket: WebSocket) -> None:
    manager = get_container().websocket_manager
    await websocket.accept()
    await manager.events.add(websocket)
    logger.info("Client connected to /ws/events")
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await manager.events.remove(websocket)
        logger.info("Client disconnected from /ws/events")


@router.websocket("/ws/alerts")
async def ws_alerts(websocket: WebSocket) -> None:
    manager = get_container().websocket_manager
    await websocket.accept()
    await manager.alerts.add(websocket)
    logger.info("Client connected to /ws/alerts")
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await manager.alerts.remove(websocket)
        logger.info("Client disconnected from /ws/alerts")
