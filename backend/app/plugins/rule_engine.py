"""Rule Engine plugin: context scoring, allowlists, custom rules, risk mapping.

This is where user-configurable and heuristic *rules* live, as distinct from
the fixed regex/entropy/validation signal producers: keyword-proximity
context adjustment, placeholder/dummy-value suppression, allowlist
suppression, custom user-defined regex rules, overlap deduplication, and the
confidence -> risk-level mapping used for the dashboard and alert threshold.
"""

from __future__ import annotations

import re

from app.detectors.heuristics import context_score_adjustment, looks_like_placeholder, risk_level_for
from app.domain.entities import Match
from app.domain.enums import RiskLevel, SensitiveDataType
from app.plugins.base import EnginePlugin


class RuleEngine(EnginePlugin):
    """Context/heuristic scoring rules and risk-level mapping."""

    name = "rule_engine"

    def __init__(self) -> None:
        self._custom_pattern_cache: dict[str, re.Pattern[str] | None] = {}

    def context_adjustment(self, text: str, start: int, end: int) -> float:
        return context_score_adjustment(text, start, end)

    def is_placeholder(self, value: str) -> bool:
        return looks_like_placeholder(value)

    def risk_level(self, data_type: SensitiveDataType, confidence: float) -> RiskLevel:
        return risk_level_for(data_type, confidence)

    def is_allowlisted(self, value: str, allowlist_patterns: list[str] | None) -> bool:
        if not allowlist_patterns:
            return False
        for raw_pattern in allowlist_patterns:
            try:
                if re.search(raw_pattern, value):
                    return True
            except re.error:
                if raw_pattern.lower() in value.lower():
                    return True
        return False

    def compile_custom_pattern(self, pattern: str) -> re.Pattern[str] | None:
        """Compile and cache a user-supplied regex; invalid patterns are cached as None."""
        if pattern not in self._custom_pattern_cache:
            try:
                self._custom_pattern_cache[pattern] = re.compile(pattern)
            except re.error:
                self._custom_pattern_cache[pattern] = None
        return self._custom_pattern_cache[pattern]

    def deduplicate_overlaps(self, matches: list[Match]) -> list[Match]:
        """Keep the highest-confidence match when two spans overlap (e.g. IBAN vs bank account)."""
        if not matches:
            return matches

        deduped: list[Match] = []
        for match in matches:
            overlapping = next(
                (
                    existing
                    for existing in deduped
                    if existing.start < match.end and match.start < existing.end
                ),
                None,
            )
            if overlapping is None:
                deduped.append(match)
            elif match.confidence > overlapping.confidence:
                deduped.remove(overlapping)
                deduped.append(match)

        deduped.sort(key=lambda m: m.start)
        return deduped
