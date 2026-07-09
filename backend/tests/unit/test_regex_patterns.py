"""Unit tests for the raw regex patterns and structural validators."""

from __future__ import annotations

from app.detectors.regex_patterns import (
    PATTERNS,
    iban_check,
    is_routable_ip,
    luhn_check,
)
from app.domain.enums import SensitiveDataType


def test_email_pattern_matches_valid_address():
    assert PATTERNS[SensitiveDataType.EMAIL].search("reach me at test.user@example.co.uk")


def test_email_pattern_rejects_missing_domain():
    assert not PATTERNS[SensitiveDataType.EMAIL].search("this is not an email @ all")


def test_aws_key_pattern_matches():
    assert PATTERNS[SensitiveDataType.AWS_KEY].search("AKIAIOSFODNN7EXAMPLE")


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


def test_luhn_check_accepts_valid_test_card():
    assert luhn_check("4532015112830366")


def test_luhn_check_rejects_invalid_number():
    assert not luhn_check("4532015112830367")


def test_luhn_check_rejects_too_short_number():
    assert not luhn_check("123456")


def test_iban_check_accepts_valid_german_iban():
    assert iban_check("DE89 3704 0044 0532 0130 00")


def test_iban_check_rejects_bad_checksum():
    assert not iban_check("DE89 3704 0044 0532 0130 01")


def test_is_routable_ip_flags_public_address():
    assert is_routable_ip("8.8.8.8")


def test_is_routable_ip_excludes_private_ranges():
    assert not is_routable_ip("192.168.1.1")
    assert not is_routable_ip("10.0.0.5")
    assert not is_routable_ip("127.0.0.1")
