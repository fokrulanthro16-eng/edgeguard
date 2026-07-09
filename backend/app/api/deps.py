"""FastAPI dependency providers.

Every route handler pulls services via `Depends(get_*_service)` rather than
importing the container directly, keeping route modules testable in
isolation (tests can override these dependencies with fakes via
`app.dependency_overrides`).
"""

from __future__ import annotations

from app.core.di import Container, get_container
from app.core.event_bus import EventBus
from app.services.detection_service import DetectionService
from app.services.history_service import HistoryService
from app.services.llm_service import LlmService
from app.services.monitor_service import MonitorService
from app.services.settings_service import SettingsService
from app.services.system_service import SystemService


def get_app_container() -> Container:
    return get_container()


def get_detection_service() -> DetectionService:
    return get_container().detection_service


def get_monitor_service() -> MonitorService:
    return get_container().monitor_service


def get_settings_service() -> SettingsService:
    return get_container().settings_service


def get_history_service() -> HistoryService:
    return get_container().history_service


def get_system_service() -> SystemService:
    return get_container().system_service


def get_llm_service() -> LlmService:
    return get_container().llm_service


def get_event_bus_dep() -> EventBus:
    return get_container().event_bus
