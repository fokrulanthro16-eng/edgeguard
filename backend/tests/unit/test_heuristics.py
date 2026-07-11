"""Unit tests for entropy/heuristic scoring helpers."""

from __future__ import annotations

from app.detectors.heuristics import (
    context_score_adjustment,
    has_repeated_or_sequential_digits,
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


def test_has_repeated_or_sequential_digits_flags_all_same_digit():
    assert has_repeated_or_sequential_digits("1111111111111111")


def test_has_repeated_or_sequential_digits_flags_ascending_run():
    assert has_repeated_or_sequential_digits("0123456789")


def test_has_repeated_or_sequential_digits_allows_realistic_number():
    assert not has_repeated_or_sequential_digits("4532015112830366")


def test_has_repeated_or_sequential_digits_ignores_short_values():
    assert not has_repeated_or_sequential_digits("1111")


def test_context_score_adjustment_boosts_near_sensitive_keyword():
    text = "Here is the password: aK9mQ2zP7vN4xJ8wL3 for the admin account."
    start = text.index("aK9mQ2zP7vN4xJ8wL3")
    end = start + len("aK9mQ2zP7vN4xJ8wL3")
    assert context_score_adjustment(text, start, end) > 0


def test_context_score_adjustment_demotes_near_placeholder_keyword():
    text = "This is example documentation: aK9mQ2zP7vN4xJ8wL3 is a sample value."
    start = text.index("aK9mQ2zP7vN4xJ8wL3")
    end = start + len("aK9mQ2zP7vN4xJ8wL3")
    assert context_score_adjustment(text, start, end) < 0


def test_context_score_adjustment_neutral_with_no_nearby_keywords():
    text = "The quick brown fox aK9mQ2zP7vN4xJ8wL3 jumps over the lazy dog."
    start = text.index("aK9mQ2zP7vN4xJ8wL3")
    end = start + len("aK9mQ2zP7vN4xJ8wL3")
    assert context_score_adjustment(text, start, end) == 0.0


def test_context_score_adjustment_does_not_cross_clause_boundary():
    """A demote keyword belonging to a different, comma-separated clause must
    not bleed into a match's context window (regression for the AWS
    "EXAMPLE"-in-one-secret demoting an unrelated password bug)."""
    text = "My AWS key is AKIAIOSFODNN7EXAMPLE, password: hunter2"
    start = text.index("hunter2")
    end = start + len("hunter2")
    assert context_score_adjustment(text, start, end) > 0


def test_risk_level_for_critical_type_high_confidence():
    assert risk_level_for(SensitiveDataType.PRIVATE_KEY, 0.95) == RiskLevel.CRITICAL


def test_risk_level_for_low_confidence_downgrades():
    assert risk_level_for(SensitiveDataType.PRIVATE_KEY, 0.2) == RiskLevel.LOW


def test_max_risk_picks_highest_severity():
    assert max_risk([RiskLevel.LOW, RiskLevel.CRITICAL, RiskLevel.MEDIUM]) == RiskLevel.CRITICAL


def test_max_risk_empty_list_defaults_safe():
    assert max_risk([]) == RiskLevel.SAFE
