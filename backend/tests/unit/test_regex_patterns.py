"""Unit tests for the raw regex patterns and structural validators."""

from __future__ import annotations

from app.detectors.regex_patterns import (
    PATTERNS,
    iban_check,
    is_dummy_card_number,
    is_routable_ip,
    is_valid_ipv4,
    jwt_structure_valid,
    luhn_check,
)
from app.domain.enums import SensitiveDataType


def test_email_pattern_matches_valid_address():
    assert PATTERNS[SensitiveDataType.EMAIL].search("reach me at test.user@example.co.uk")


def test_email_pattern_rejects_missing_domain():
    assert not PATTERNS[SensitiveDataType.EMAIL].search("this is not an email @ all")


def test_aws_key_pattern_matches():
    assert PATTERNS[SensitiveDataType.AWS_KEY].search("AKIAIOSFODNN7EXAMPLE")


def test_google_api_key_pattern_matches():
    assert PATTERNS[SensitiveDataType.GOOGLE_API_KEY].search("AIzaSyD-9tSrke72PouQMnMX-a7eZSW0jkFMBWY")


def test_github_token_pattern_matches():
    assert PATTERNS[SensitiveDataType.GITHUB_TOKEN].search("ghp_1234567890abcdefghij1234567890ABCDEF")


def test_bearer_token_pattern_matches():
    assert PATTERNS[SensitiveDataType.BEARER_TOKEN].search(
        "Authorization: Bearer aK9mQ2zP7vN4xJ8wL3.abc-DEF_123"
    )


def test_mac_address_pattern_matches():
    assert PATTERNS[SensitiveDataType.MAC_ADDRESS].search("00:1A:2B:3C:4D:5E")


def test_db_connection_string_pattern_matches():
    assert PATTERNS[SensitiveDataType.DB_CONNECTION_STRING].search(
        "postgres://admin:s3cr3tpass@db.internal:5432/prod"
    )


def test_env_secret_pattern_matches_secret_suffixed_variable():
    assert PATTERNS[SensitiveDataType.ENV_SECRET].search("STRIPE_API_KEY=zK9dQ2xM7pL4vC8wR3tY6nF1")


def test_env_secret_pattern_ignores_unrelated_variable():
    assert not PATTERNS[SensitiveDataType.ENV_SECRET].search("APP_NAME=edgeguard")


def test_url_with_secret_pattern_matches():
    assert PATTERNS[SensitiveDataType.URL_WITH_SECRET].search(
        "https://admin:hunter2@internal.example.com/dashboard"
    )


def test_jwt_pattern_matches_three_segment_token():
    token = (
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJzdWIiOiIxMjM0NTY3ODkwIn0."
        "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    )
    assert PATTERNS[SensitiveDataType.JWT].search(token)


def test_private_key_pattern_matches_pem_header():
    assert PATTERNS[SensitiveDataType.PRIVATE_KEY].search("-----BEGIN RSA PRIVATE KEY-----")


def test_ssh_key_pattern_matches():
    assert PATTERNS[SensitiveDataType.SSH_KEY].search("ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABgQC7 user@host")


def test_personal_name_pattern_matches_real_introduction():
    m = PATTERNS[SensitiveDataType.PERSONAL_NAME].search("Hi, my name is John Smith and I work here.")
    assert m is not None
    assert m.group("value") == "John Smith"


def test_personal_name_pattern_ignores_lowercase_words_after_trigger_phrase():
    """Regression test: the case-insensitive `(?i)` flag used to apply to the
    whole pattern, including the `[A-Z]` capitalization check meant to filter
    out ordinary lowercase words, so "I am going for a walk" was misdetected
    as the name "going for"."""
    assert (
        PATTERNS[SensitiveDataType.PERSONAL_NAME].search(
            "The weather is nice today and I am going for a walk in the park."
        )
        is None
    )


def test_luhn_check_accepts_valid_test_card():
    assert luhn_check("4532015112830366")


def test_luhn_check_rejects_invalid_number():
    assert not luhn_check("4532015112830367")


def test_luhn_check_rejects_too_short_number():
    assert not luhn_check("123456")


def test_is_dummy_card_number_flags_known_test_cards():
    assert is_dummy_card_number("4111 1111 1111 1111")
    assert is_dummy_card_number("4242424242424242")


def test_is_dummy_card_number_allows_real_looking_card():
    assert not is_dummy_card_number("4532015112830366")


def test_iban_check_accepts_valid_german_iban():
    assert iban_check("DE89 3704 0044 0532 0130 00")


def test_iban_check_rejects_bad_checksum():
    assert not iban_check("DE89 3704 0044 0532 0130 01")


def test_iban_check_rejects_wrong_length_for_country():
    assert not iban_check("DE89 3704 0044 0532 0130")


def test_is_routable_ip_flags_public_address():
    assert is_routable_ip("8.8.8.8")


def test_is_routable_ip_excludes_private_ranges():
    assert not is_routable_ip("192.168.1.1")
    assert not is_routable_ip("10.0.0.5")
    assert not is_routable_ip("127.0.0.1")


def test_is_valid_ipv4_accepts_valid_address():
    assert is_valid_ipv4("192.168.1.1")


def test_is_valid_ipv4_rejects_out_of_range_octet():
    assert not is_valid_ipv4("256.1.1.1")


def test_is_valid_ipv4_rejects_leading_zero_octet():
    assert not is_valid_ipv4("192.168.01.1")


def test_is_valid_ipv4_rejects_wrong_segment_count():
    assert not is_valid_ipv4("192.168.1")


def test_jwt_structure_valid_accepts_real_header_and_payload():
    token = (
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJzdWIiOiIxMjM0NTY3ODkwIn0."
        "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    )
    assert jwt_structure_valid(token)


def test_jwt_structure_valid_rejects_non_base64_segments():
    assert not jwt_structure_valid("not-json.also-not-json.signature")


def test_jwt_structure_valid_rejects_wrong_segment_count():
    assert not jwt_structure_valid("only.two-segments")
