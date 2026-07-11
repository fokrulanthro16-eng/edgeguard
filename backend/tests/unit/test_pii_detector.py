"""Unit tests for the composite `PiiDetector`."""

from __future__ import annotations

from app.domain.entities import CustomRule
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


def test_detects_google_api_key(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["google_api_key"])
    assert any(m.data_type == SensitiveDataType.GOOGLE_API_KEY for m in matches)


def test_detects_github_token(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["github_token"])
    assert any(m.data_type == SensitiveDataType.GITHUB_TOKEN for m in matches)


def test_detects_mac_address(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["mac_address"])
    assert any(m.data_type == SensitiveDataType.MAC_ADDRESS for m in matches)


def test_detects_db_connection_string(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["db_connection_string"])
    assert any(m.data_type == SensitiveDataType.DB_CONNECTION_STRING for m in matches)


def test_detects_env_secret(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["env_secret"])
    assert any(m.data_type == SensitiveDataType.ENV_SECRET for m in matches)


def test_detects_url_with_embedded_secret(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["url_with_secret"])
    assert any(m.data_type == SensitiveDataType.URL_WITH_SECRET for m in matches)


def test_detects_valid_iban(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["iban"])
    assert any(m.data_type == SensitiveDataType.IBAN for m in matches)


def test_detects_authorization_header(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["authorization_header"])
    assert any(m.data_type == SensitiveDataType.AUTHORIZATION_HEADER for m in matches)


def test_detects_sensitive_filename(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["sensitive_filename"])
    data_types = {m.data_type for m in matches}
    assert SensitiveDataType.SENSITIVE_FILENAME in data_types


def test_clean_text_produces_no_matches(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["clean"])
    assert matches == []


def test_empty_text_produces_no_matches(pii_detector):
    assert pii_detector.detect("") == []


def test_placeholder_api_key_is_suppressed(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["placeholder_api_key"])
    assert not any(m.data_type == SensitiveDataType.API_KEY for m in matches)


def test_real_looking_api_key_is_detected(pii_detector):
    matches = pii_detector.detect('api_key = "zK9dQ2xM7pL4vC8wR3tY6nF1sB5"')
    assert any(m.data_type == SensitiveDataType.API_KEY for m in matches)


def test_dummy_card_number_is_rejected(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["dummy_card"])
    assert not any(m.data_type == SensitiveDataType.CREDIT_CARD for m in matches)


def test_invalid_luhn_card_number_is_rejected(pii_detector):
    matches = pii_detector.detect("Card number: 4532015112830367")
    assert not any(m.data_type == SensitiveDataType.CREDIT_CARD for m in matches)


def test_invalid_iban_checksum_is_rejected(pii_detector):
    matches = pii_detector.detect("IBAN: DE89 3704 0044 0532 0130 01")
    assert not any(m.data_type == SensitiveDataType.IBAN for m in matches)


def test_malformed_jwt_is_rejected(pii_detector):
    matches = pii_detector.detect("eyJhbGciOiJIUzI1NiJ9.not-valid-base64!!!.signaturepart")
    assert not any(m.data_type == SensitiveDataType.JWT for m in matches)


def test_low_entropy_secret_looking_string_is_rejected(pii_detector):
    matches = pii_detector.detect('api_key = "aaaaaaaaaaaaaaaa"')
    assert not any(m.data_type == SensitiveDataType.API_KEY for m in matches)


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


def test_live_enabled_types_override_takes_precedence_over_constructor_default(pii_detector):
    """Regression test for the settings-wiring bug: a live per-call `enabled_types`
    override must be honored even though the detector was constructed with every
    type enabled by default."""
    text = SAMPLE_TEXTS["aws_key"] + " " + SAMPLE_TEXTS["email"]
    matches = pii_detector.detect(text, enabled_types={SensitiveDataType.EMAIL})
    assert matches
    assert all(m.data_type == SensitiveDataType.EMAIL for m in matches)


def test_custom_rule_is_applied_when_custom_type_enabled(pii_detector):
    rules = [CustomRule(name="ticket_id", pattern=r"TICKET-\d{5,}")]
    matches = pii_detector.detect(
        "Please see TICKET-98765 for context.",
        enabled_types={SensitiveDataType.CUSTOM},
        custom_rules=rules,
    )
    assert any(
        m.data_type == SensitiveDataType.CUSTOM and m.detector_name == "custom_rule:ticket_id"
        for m in matches
    )


def test_disabled_custom_rule_is_not_applied(pii_detector):
    rules = [CustomRule(name="ticket_id", pattern=r"TICKET-\d{5,}", enabled=False)]
    matches = pii_detector.detect(
        "Please see TICKET-98765 for context.",
        enabled_types={SensitiveDataType.CUSTOM},
        custom_rules=rules,
    )
    assert not any(m.data_type == SensitiveDataType.CUSTOM for m in matches)


def test_invalid_custom_regex_pattern_is_ignored_not_raised(pii_detector):
    rules = [CustomRule(name="broken", pattern="(unterminated[")]
    matches = pii_detector.detect("some text", enabled_types={SensitiveDataType.CUSTOM}, custom_rules=rules)
    assert matches == []


def test_allowlist_pattern_suppresses_matching_value(pii_detector):
    matches = pii_detector.detect(
        SAMPLE_TEXTS["email"],
        enabled_types={SensitiveDataType.EMAIL},
        allowlist_patterns=["jane.doe@example.com"],
    )
    assert matches == []


def test_confidence_threshold_filters_low_confidence_matches(pii_detector):
    matches = pii_detector.detect(SAMPLE_TEXTS["email"], confidence_threshold=0.999)
    assert matches == []


def test_unrelated_secret_confidence_is_not_contaminated_by_a_nearby_placeholder_match(pii_detector):
    """Regression test: a placeholder keyword embedded in one secret's own
    value (the literal "EXAMPLE" inside the AWS documentation key
    AKIAIOSFODNN7EXAMPLE) must not leak into a different, unrelated secret's
    context window just because the two happen to sit close together in the
    same text."""
    isolated = pii_detector.detect("password: hunter2")
    combined = pii_detector.detect(
        "My AWS key is AKIAIOSFODNN7EXAMPLE and my card is 4532 0151 1283 0366, password: hunter2"
    )

    isolated_password = next(m for m in isolated if m.data_type == SensitiveDataType.PASSWORD)
    combined_password = next(m for m in combined if m.data_type == SensitiveDataType.PASSWORD)
    assert combined_password.confidence == isolated_password.confidence

    combined_card = next(m for m in combined if m.data_type == SensitiveDataType.CREDIT_CARD)
    assert combined_card.confidence == 0.9
    assert "reduced" not in combined_card.reason
