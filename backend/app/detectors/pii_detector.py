"""The composite PII/secret detector: EdgeGuard's deterministic detection engine.

`PiiDetector.detect()` runs every enabled pattern in `regex_patterns.PATTERNS`
plus any user-defined custom rules over the input text, applies data-type-
specific structural validation (Luhn, IBAN checksum, JWT structure, IPv4
octet range, Shannon entropy) to suppress false positives, applies keyword-
proximity context scoring, and returns a flat list of `Match` objects with
calibrated confidence scores and a human-readable reason. This is the only
detection stage in EdgeGuard -- everything runs in-process, in well under a
millisecond per KB of text, with no model to load and no network calls.
"""

from __future__ import annotations

import re

from app.detectors.base import Detector, clamp_confidence, data_type_base_confidence
from app.detectors.heuristics import (
    context_score_adjustment,
    looks_like_placeholder,
    shannon_entropy,
)
from app.detectors.regex_patterns import (
    PATTERNS,
    iban_check,
    is_dummy_card_number,
    is_routable_ip,
    is_valid_ipv4,
    jwt_structure_valid,
    luhn_check,
)
from app.domain.entities import CustomRule, Match
from app.domain.enums import SensitiveDataType

_HIGH_ENTROPY_TYPES = {
    SensitiveDataType.API_KEY,
    SensitiveDataType.AWS_KEY,
    SensitiveDataType.AZURE_KEY,
    SensitiveDataType.GOOGLE_API_KEY,
    SensitiveDataType.GITHUB_TOKEN,
    SensitiveDataType.OAUTH_TOKEN,
    SensitiveDataType.BEARER_TOKEN,
    SensitiveDataType.SOURCE_CODE_SECRET,
    SensitiveDataType.ENV_SECRET,
    SensitiveDataType.PASSWORD,
}

_MIN_ENTROPY_BITS = 2.8


class PiiDetector(Detector):
    """Regex + heuristic scanner covering every EdgeGuard sensitive-data category."""

    name = "pii_heuristic_detector"

    def __init__(self, enabled_types: set[SensitiveDataType] | None = None) -> None:
        """`enabled_types` is a fallback default; callers normally pass live overrides to `detect()`."""
        self.enabled_types = enabled_types or set(SensitiveDataType)
        self._custom_pattern_cache: dict[str, re.Pattern[str] | None] = {}

    def detect(
        self,
        text: str,
        *,
        enabled_types: set[SensitiveDataType] | None = None,
        custom_rules: list[CustomRule] | None = None,
        allowlist_patterns: list[str] | None = None,
        confidence_threshold: float = 0.0,
    ) -> list[Match]:
        """Scan `text` and return all validated matches above `confidence_threshold`, sorted by position.

        `enabled_types`, `custom_rules`, `allowlist_patterns`, and
        `confidence_threshold` are sourced from live user settings on every
        call (rather than being fixed at construction time) so that
        settings changes take effect immediately without recreating the
        detector or restarting the app.
        """
        if not text:
            return []

        active_types = enabled_types if enabled_types is not None else self.enabled_types
        matches: list[Match] = []

        for data_type in active_types:
            pattern = PATTERNS.get(data_type)
            if pattern is None:
                continue
            for m in pattern.finditer(text):
                value = m.group("value") if "value" in m.groupdict() and m.group("value") else m.group(0)
                result = self._score(data_type, value, text, m.start(), m.end())
                if result is None:
                    continue
                confidence, reason = result
                if confidence < confidence_threshold:
                    continue
                if self._is_allowlisted(value, allowlist_patterns):
                    continue
                matches.append(
                    Match(
                        data_type=data_type,
                        value=value,
                        start=m.start(),
                        end=m.end(),
                        detector_name=self.name,
                        confidence=confidence,
                        reason=reason,
                    )
                )

        if custom_rules and SensitiveDataType.CUSTOM in active_types:
            matches.extend(
                self._scan_custom_rules(text, custom_rules, allowlist_patterns, confidence_threshold)
            )

        matches.sort(key=lambda match: match.start)
        return self._deduplicate_overlaps(matches)

    def _scan_custom_rules(
        self,
        text: str,
        custom_rules: list[CustomRule],
        allowlist_patterns: list[str] | None,
        confidence_threshold: float,
    ) -> list[Match]:
        found: list[Match] = []
        for rule in custom_rules:
            if not rule.enabled:
                continue
            compiled = self._compile_custom_pattern(rule.pattern)
            if compiled is None:
                continue
            for m in compiled.finditer(text):
                value = m.group(0)
                if not value or looks_like_placeholder(value):
                    continue
                confidence = clamp_confidence(
                    rule.confidence + context_score_adjustment(text, m.start(), m.end())
                )
                if confidence < confidence_threshold:
                    continue
                if self._is_allowlisted(value, allowlist_patterns):
                    continue
                found.append(
                    Match(
                        data_type=SensitiveDataType.CUSTOM,
                        value=value,
                        start=m.start(),
                        end=m.end(),
                        detector_name=f"custom_rule:{rule.name}",
                        confidence=confidence,
                        reason=f"Matched custom rule '{rule.name}'",
                    )
                )
        return found

    def _compile_custom_pattern(self, pattern: str) -> re.Pattern[str] | None:
        """Compile and cache a user-supplied regex; invalid patterns are cached as None."""
        if pattern not in self._custom_pattern_cache:
            try:
                self._custom_pattern_cache[pattern] = re.compile(pattern)
            except re.error:
                self._custom_pattern_cache[pattern] = None
        return self._custom_pattern_cache[pattern]

    @staticmethod
    def _is_allowlisted(value: str, allowlist_patterns: list[str] | None) -> bool:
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

    def _score(
        self, data_type: SensitiveDataType, value: str, text: str, start: int, end: int
    ) -> tuple[float, str] | None:
        """Return (confidence, reason) for a raw match, or None to discard it as a false positive."""
        base = data_type_base_confidence(data_type)
        reason = f"Matches {data_type.value.replace('_', ' ')} pattern"

        if looks_like_placeholder(value):
            return None

        if data_type == SensitiveDataType.CREDIT_CARD:
            if is_dummy_card_number(value) or not luhn_check(value):
                return None
            base = 0.9
            reason = "Valid card number (Luhn checksum passed)"

        elif data_type == SensitiveDataType.IBAN:
            if not iban_check(value):
                return None
            base = 0.95
            reason = "Valid IBAN (mod-97 checksum passed)"

        elif data_type == SensitiveDataType.IP_ADDRESS:
            if "." in value and not is_valid_ipv4(value):
                return None
            base = 0.8 if is_routable_ip(value) else 0.4
            reason = (
                "Publicly routable IP address" if is_routable_ip(value) else "Private/loopback IP address"
            )

        elif data_type == SensitiveDataType.JWT:
            if not jwt_structure_valid(value):
                return None
            reason = "Structurally valid JWT (header/payload decode as JSON)"

        elif data_type == SensitiveDataType.MAC_ADDRESS:
            reason = "Matches MAC address format"

        elif data_type == SensitiveDataType.DB_CONNECTION_STRING:
            reason = "Database connection string with embedded credentials"

        elif data_type == SensitiveDataType.URL_WITH_SECRET:
            reason = "URL contains embedded username/password credentials"

        elif data_type == SensitiveDataType.ENV_SECRET:
            reason = "Environment-style assignment of a secret-looking value"

        elif data_type in _HIGH_ENTROPY_TYPES:
            entropy = shannon_entropy(value)
            if entropy < _MIN_ENTROPY_BITS:
                return None
            base = clamp_confidence(base + min(0.1, (entropy - _MIN_ENTROPY_BITS) * 0.05))
            reason = f"High-entropy secret-like string ({entropy:.1f} bits/char)"

        elif data_type == SensitiveDataType.PHONE_NUMBER:
            digits_only = "".join(ch for ch in value if ch.isdigit())
            if len(digits_only) < 7 or len(digits_only) > 15:
                return None

        elif data_type == SensitiveDataType.PERSONAL_NAME:
            reason = "Name mentioned in a self-introduction phrase"

        adjustment = context_score_adjustment(text, start, end)
        confidence = clamp_confidence(base + adjustment)
        if adjustment > 0:
            reason += " (confidence boosted by nearby sensitive keyword)"
        elif adjustment < 0:
            reason += " (confidence reduced — looks like example/placeholder context)"

        return confidence, reason

    @staticmethod
    def _deduplicate_overlaps(matches: list[Match]) -> list[Match]:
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
