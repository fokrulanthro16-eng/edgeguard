"""Unit tests for `DetectionService`'s scan -> score -> persist pipeline."""

from __future__ import annotations

import pytest
from app.core.event_bus import Event
from app.domain.entities import ScanRequest
from app.domain.enums import EventType, MonitorSource, RiskLevel, SensitiveDataType
from app.services.detection_service import DetectionService

from tests.conftest import SAMPLE_TEXTS


@pytest.fixture
def detection_service(pii_detector, fake_history_repository, event_bus, fake_settings_service):
    return DetectionService(
        detector=pii_detector,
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


async def test_scan_never_persists_raw_sensitive_value(detection_service, fake_history_repository):
    await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["email"]))
    stored = fake_history_repository.saved[0]
    assert "jane.doe@example.com" not in stored.text_excerpt
    for match in stored.matches:
        assert "jane.doe@example.com" not in match.redacted()


async def test_scan_respects_disabled_data_types_from_live_settings(
    detection_service, fake_settings_service, fake_history_repository
):
    """Regression test: `enabled_data_types` must be read from live settings on every
    call, not just baked into the detector at construction time."""
    await fake_settings_service.update(
        enabled_data_types=[t for t in SensitiveDataType if t != SensitiveDataType.AWS_KEY]
    )
    detection = await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["aws_key"]))
    assert not detection.is_sensitive
    assert fake_history_repository.count() == 0


async def test_scan_respects_confidence_threshold_from_live_settings(
    detection_service, fake_settings_service
):
    await fake_settings_service.update(confidence_threshold=0.99)
    detection = await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["email"]))
    assert not detection.is_sensitive


async def test_scan_applies_custom_rules_from_live_settings(detection_service, fake_settings_service):
    from app.domain.entities import CustomRule

    await fake_settings_service.update(custom_rules=[CustomRule(name="ticket_id", pattern=r"TICKET-\d{5,}")])
    detection = await detection_service.scan(ScanRequest(text="Please see TICKET-98765 for context."))
    assert any(m.data_type == SensitiveDataType.CUSTOM for m in detection.matches)


async def test_scan_respects_allowlist_from_live_settings(detection_service, fake_settings_service):
    await fake_settings_service.update(allowlist_patterns=["jane.doe@example.com"])
    detection = await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["email"]))
    assert not detection.is_sensitive


async def test_scan_does_not_persist_when_history_disabled(
    detection_service, fake_settings_service, fake_history_repository
):
    await fake_settings_service.update(history_enabled=False)
    detection = await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["aws_key"]))
    assert detection.is_sensitive
    assert fake_history_repository.count() == 0


async def test_scan_still_publishes_event_when_history_disabled(
    detection_service, fake_settings_service, event_bus
):
    await fake_settings_service.update(history_enabled=False)
    received: list[Event] = []
    event_bus.subscribe(EventType.DETECTION_CREATED, lambda e: received.append(e))
    await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["aws_key"]))
    assert len(received) == 1


async def test_repeated_identical_detection_is_suppressed_within_cooldown(
    detection_service, fake_history_repository, fake_settings_service
):
    await fake_settings_service.update(detection_cooldown_seconds=60.0)
    await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["aws_key"]))
    await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["aws_key"]))
    assert fake_history_repository.count() == 1


async def test_repeated_detection_is_not_suppressed_when_cooldown_is_zero(
    detection_service, fake_history_repository, fake_settings_service
):
    await fake_settings_service.update(detection_cooldown_seconds=0.0)
    await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["aws_key"]))
    await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["aws_key"]))
    assert fake_history_repository.count() == 2


async def test_different_sensitive_values_are_not_suppressed_by_cooldown(
    detection_service, fake_history_repository, fake_settings_service
):
    await fake_settings_service.update(detection_cooldown_seconds=60.0)
    await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["aws_key"]))
    await detection_service.scan(ScanRequest(text=SAMPLE_TEXTS["email"]))
    assert fake_history_repository.count() == 2
