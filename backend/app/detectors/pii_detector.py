"""The composite PII/secret detector: EdgeGuard's primary heuristic scan stage.

`PiiDetector.detect()` runs every pattern in `regex_patterns.PATTERNS` over the
input text, applies data-type-specific structural validation (Luhn, IBAN
checksum, entropy) to suppress false positives, and returns a flat list of
`Match` objects with calibrated confidence scores. This runs entirely
in-process, in well under a millisecond per KB of text, before the (much
slower) LLM verification stage is ever invoked.
"""

from __future__ import annotations

from app.detectors.base import Detector, clamp_confidence, data_type_base_confidence
from app.detectors.heuristics import (
    keyword_proximity_boost,
    looks_like_placeholder,
    shannon_entropy,
)
from app.detectors.regex_patterns import (
    PATTERNS,
    iban_check,
    is_routable_ip,
    luhn_check,
)
from app.domain.entities import Match
from app.domain.enums import SensitiveDataType

_HIGH_ENTROPY_TYPES = {
    SensitiveDataType.API_KEY,
    SensitiveDataType.AWS_KEY,
    SensitiveDataType.AZURE_KEY,
    SensitiveDataType.OAUTH_TOKEN,
    SensitiveDataType.SOURCE_CODE_SECRET,
    SensitiveDataType.PASSWORD,
}

_MIN_ENTROPY_BITS = 2.8


class PiiDetector(Detector):
    """Regex + heuristic scanner covering all 20 EdgeGuard sensitive-data categories."""

    name = "pii_heuristic_detector"

    def __init__(self, enabled_types: set[SensitiveDataType] | None = None) -> None:
        self.enabled_types = enabled_types or set(SensitiveDataType)

    def detect(self, text: str) -> list[Match]:
        """Scan `text` and return all validated matches, sorted by position."""
        if not text:
            return []

        matches: list[Match] = []
        for data_type in self.enabled_types:
            pattern = PATTERNS.get(data_type)
            if pattern is None:
                continue
            for m in pattern.finditer(text):
                value = m.group("value") if "value" in m.groupdict() and m.group("value") else m.group(0)
                confidence = self._score(data_type, value, text, m.start())
                if confidence is None:
                    continue
                matches.append(
                    Match(
                        data_type=data_type,
                        value=value,
                        start=m.start(),
                        end=m.end(),
                        detector_name=self.name,
                        confidence=confidence,
                    )
                )

        matches.sort(key=lambda match: match.start)
        return self._deduplicate_overlaps(matches)

    def _score(self, data_type: SensitiveDataType, value: str, text: str, start: int) -> float | None:
        """Return a calibrated confidence for a raw match, or None to discard it as a false positive."""
        base = data_type_base_confidence(data_type)

        if looks_like_placeholder(value):
            return None

        if data_type == SensitiveDataType.CREDIT_CARD:
            if not luhn_check(value):
                return None
            base = 0.9

        elif data_type == SensitiveDataType.IBAN:
            if not iban_check(value):
                return None
            base = 0.95

        elif data_type == SensitiveDataType.IP_ADDRESS:
            base = 0.8 if is_routable_ip(value) else 0.4

        elif data_type in _HIGH_ENTROPY_TYPES:
            entropy = shannon_entropy(value)
            if entropy < _MIN_ENTROPY_BITS:
                return None
            base = clamp_confidence(base + min(0.1, (entropy - _MIN_ENTROPY_BITS) * 0.05))

        elif data_type == SensitiveDataType.PHONE_NUMBER:
            digits_only = "".join(ch for ch in value if ch.isdigit())
            if len(digits_only) < 7 or len(digits_only) > 15:
                return None

        elif data_type == SensitiveDataType.PERSONAL_NAME:
            base += keyword_proximity_boost(text, start, ("regards", "sincerely", "from:", "name:"))

        return clamp_confidence(base)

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
