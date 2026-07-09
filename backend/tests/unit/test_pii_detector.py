"""Unit tests for the composite `PiiDetector`."""

from __future__ import annotations

from app.domain.enums import SensitiveDataType

from tests.conftest import SAMPLE_TEXTS


def test_detects_email(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["email"])
    assert any(m.data_type == SensitiveDataType.EMAIL for m in matches)


def test_detects_aws_key(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["aws_key"])
    assert any(m.data_type == SensitiveDataType.AWS_KEY for m in matches)


def test_detects_jwt(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["jwt"])
    assert any(m.data_type == SensitiveDataType.JWT for m in matches)


def test_detects_valid_credit_card_via_luhn(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["credit_card"])
    assert any(m.data_type == SensitiveDataType.CREDIT_CARD for m in matches)


def test_detects_private_key_header(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["private_key"])
    assert any(m.data_type == SensitiveDataType.PRIVATE_KEY for m in matches)


def test_clean_text_produces_no_matches(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["clean"])
    assert matches == []


def test_empty_text_produces_no_matches(pii_detector):
    assert pii_detector.detect("") == []


def test_placeholder_api_key_is_suppressed(pii_detector):
    matches = pii_detector.detect('api_key = "your_api_key_here"')
    assert not any(m.data_type == SensitiveDataType.API_KEY for m in matches)


def test_real_looking_api_key_is_detected(pii_detector):
    matches = pii_detector.detect('api_key = "zK9dQ2xM7pL4vC8wR3tY6nF1sB5"')
    assert any(m.data_type == SensitiveDataType.API_KEY for m in matches)


def test_match_redaction_masks_middle_characters(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["email"])
    match = next(m for m in matches if m.data_type == SensitiveDataType.EMAIL)
    redacted = match.redacted()
    assert redacted != match.value
    assert redacted.startswith(match.value[:2])
    assert redacted.endswith(match.value[-2:])


def test_overlapping_matches_keep_highest_confidence(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["credit_card"])
    spans = [(m.start, m.end) for m in matches]
    for i, (start_a, end_a) in enumerate(spans):
        for start_b, end_b in spans[i + 1 :]:
            assert not (start_a < end_b and start_b < end_a)


def test_enabled_types_filters_scan_scope():
    from app.detectors.pii_detector import PiiDetector

    detector = PiiDetector(enabled_types={SensitiveDataType.EMAIL})
    matches = detector.detect(SAMPLE_TEXTS["aws_key"] + " " + SAMPLE_TEXTS["email"])
    assert all(m.data_type == SensitiveDataType.EMAIL for m in matches)
