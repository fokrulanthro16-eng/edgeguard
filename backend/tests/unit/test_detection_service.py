"""Unit tests for `DetectionService`'s scan -> verify -> score -> persist pipeline."""

from __future__ import annotations

import pytest
from app.core.event_bus import Event
from app.domain.entities import ScanRequest
from app.domain.enums import EventType, MonitorSource, RiskLevel
from app.services.detection_service import DetectionService

from tests.conftest import SAMPLE_TEXTS


@pytest.fixture
def detection_service(
    pii_detector, fake_llm_service, fake_history_repository, event_bus, fake_settings_service
):
    return DetectionService(
        detector=pii_detector,
        llm_service=fake_llm_service,
        history_repository=fake_history_repository,
        event_bus=event_bus,
        settings_service=fake_settings_service,
    )


async def test_scan_clean_text_is_safe_and_not_persisted(detection_service, fake_history_repository):
    detection = await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["clean"]))
    assert detection.risk_level == RiskLevel.SAFE
    assert not detection.is_sensitive
    assert fake_history_repository.count() == 0


async def test_scan_sensitive_text_is_persisted(detection_service, fake_history_repository):
    detection = await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["aws_key"]))
    assert detection.is_sensitive
    assert fake_history_repository.count() == 1


async def test_scan_invokes_llm_verification_when_matches_found(detection_service, fake_llm_service):
    await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["aws_key"]))
    assert len(fake_llm_service.calls) == 1


async def test_scan_skips_llm_verification_for_clean_text(detection_service, fake_llm_service):
    await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["clean"]))
    assert len(fake_llm_service.calls) == 0


async def test_scan_respects_use_llm_verification_flag(detection_service, fake_llm_service):
    await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["aws_key"], use_llm_verification=False))
    assert len(fake_llm_service.calls) == 0


async def test_structurally_confirmed_secret_is_never_downgraded_to_safe(detection_service, fake_llm_service):
    fake_llm_service._verified_risk = RiskLevel.LOW
    detection = await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["private_key"]))
    assert detection.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL)


async def test_scan_publishes_detection_created_event(detection_service, event_bus):
    received: list[Event] = []
    event_bus.subscribe(EventType.DETECTION_CREATED, lambda e: received.append(e))
    await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["aws_key"]))
    assert len(received) == 1
    assert received[0].payload["detection"].is_sensitive


async def test_scan_sets_monitor_source(detection_service):
    detection = await detection_service.scan(
        ScanRequest(text=SAMPLE_TEXTS["aws_key"], source=MonitorSource.SCREEN)
    )
    assert detection.source == MonitorSource.SCREEN
