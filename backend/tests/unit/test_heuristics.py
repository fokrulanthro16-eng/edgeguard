"""Unit tests for entropy/heuristic scoring helpers."""

from __future__ import annotations

from app.detectors.heuristics import (
    looks_like_placeholder,
    max_risk,
    risk_level_for,
    shannon_entropy,
)
from app.domain.enums import RiskLevel, SensitiveDataType


def test_shannon_entropy_high_for_random_secret():
    assert shannon_entropy("aK9$mQ2!zP7#vN4x") > 3.0


def test_shannon_entropy_low_for_repetitive_string():
    assert shannon_entropy("aaaaaaaaaaaaaaaa") < 0.5


def test_shannon_entropy_empty_string_is_zero():
    assert shannon_entropy("") == 0.0


def test_looks_like_placeholder_detects_common_dummy_values():
    assert looks_like_placeholder("your_api_key_here")
    assert looks_like_placeholder("XXXXXXXX")
    assert looks_like_placeholder("00000000")


def test_looks_like_placeholder_allows_real_looking_values():
    assert not looks_like_placeholder("sk-proj-aK9mQ2zP7vN4xJ8wL3")


def test_risk_level_for_critical_type_high_confidence():
    assert risk_level_for(SensitiveDataType.PRIVATE_KEY, 0.95) == RiskLevel.CRITICAL


def test_risk_level_for_low_confidence_downgrades():
    assert risk_level_for(SensitiveDataType.PRIVATE_KEY, 0.2) == RiskLevel.LOW


def test_max_risk_picks_highest_severity():
    assert max_risk([RiskLevel.LOW, RiskLevel.CRITICAL, RiskLevel.MEDIUM]) == RiskLevel.CRITICAL


def test_max_risk_empty_list_defaults_safe():
    assert max_risk([]) == RiskLevel.SAFE
