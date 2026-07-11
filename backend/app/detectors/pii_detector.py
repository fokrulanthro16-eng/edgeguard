"""The Core Engine: EdgeGuard's deterministic detection pipeline orchestrator.

`PiiDetector` (aliased as `CoreEngine` in `app.plugins.core_engine`) composes
four named plugins -- `RegexEngine`, `EntropyEngine`, `ValidationEngine`, and
`RuleEngine` -- plus an optional, currently-unimplemented `AIPlugin` slot. It
runs every enabled pattern from the Regex Engine over the input text, applies
data-type-specific structural validation (Validation Engine) and entropy
scoring (Entropy Engine) to suppress false positives, applies keyword-
proximity context scoring and risk mapping (Rule Engine), and returns a flat
list of `Match` objects with calibrated confidence scores and a human-
readable reason. Everything runs in-process, in well under a millisecond per
KB of text, with no model to load and no network calls.
"""

from __future__ import annotations

from app.detectors.base import Detector, clamp_confidence, data_type_base_confidence
from app.domain.entities import CustomRule, Match
from app.domain.enums import SensitiveDataType
from app.plugins.ai_plugin import AIPlugin
from app.plugins.entropy_engine import EntropyEngine
from app.plugins.regex_engine import RegexEngine
from app.plugins.rule_engine import RuleEngine
from app.plugins.validation_engine import ValidationEngine


def _mask_unrelated_spans(text: str, spans: list[tuple[int, int]], start: int, end: int) -> str:
    """Blank out (with spaces) every match span that doesn't overlap `[start, end)`.

    Used to build the text a given match's context-keyword scoring sees. Two
    unrelated secrets sitting a few dozen characters apart on the same line
    (e.g. an AWS example key followed by a real password) would otherwise let
    a keyword baked into *one* match's own value (the literal "EXAMPLE" inside
    `AKIAIOSFODNN7EXAMPLE`) leak into the other match's context window and
    wrongly demote or boost its confidence. Spans that overlap `[start, end)`
    (including the match's own span) are left untouched so self-referential
    context -- e.g. that same "EXAMPLE" demoting the AWS key match itself --
    still works.
    """
    if not spans:
        return text
    chars = list(text)
    for s, e in spans:
        if s < end and e > start:
            continue
        for i in range(s, e):
            chars[i] = " "
    return "".join(chars)


class PiiDetector(Detector):
    """Regex + heuristic scanner covering every EdgeGuard sensitive-data category."""

    name = "pii_heuristic_detector"

    def __init__(
        self,
        enabled_types: set[SensitiveDataType] | None = None,
        *,
        regex_engine: RegexEngine | None = None,
        entropy_engine: EntropyEngine | None = None,
        validation_engine: ValidationEngine | None = None,
        rule_engine: RuleEngine | None = None,
        ai_plugin: AIPlugin | None = None,
    ) -> None:
        """`enabled_types` is a fallback default; callers normally pass live overrides to `detect()`.

        The four engine plugins default to their standard implementation but
        can be swapped (e.g. in tests) since each is a small, independently
        constructible class. `ai_plugin` is a reserved extension point -- no
        implementation ships, and it is never invoked unless a caller
        explicitly supplies one.
        """
        self.enabled_types = enabled_types or set(SensitiveDataType)
        self._regex_engine = regex_engine or RegexEngine()
        self._entropy_engine = entropy_engine or EntropyEngine()
        self._validation_engine = validation_engine or ValidationEngine()
        self._rule_engine = rule_engine or RuleEngine()
        self._ai_plugin = ai_plugin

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

        raw_candidates: list[tuple[SensitiveDataType, str, int, int]] = []
        for data_type in active_types:
            for m in self._regex_engine.iter_matches(text, data_type):
                value = m.group("value") if "value" in m.groupdict() and m.group("value") else m.group(0)
                raw_candidates.append((data_type, value, m.start(), m.end()))
        all_spans = [(c[2], c[3]) for c in raw_candidates]

        for data_type, value, start, end in raw_candidates:
            context_text = _mask_unrelated_spans(text, all_spans, start, end)
            result = self._score(data_type, value, context_text, start, end)
            if result is None:
                continue
            confidence, reason = result
            if confidence < confidence_threshold:
                continue
            if self._rule_engine.is_allowlisted(value, allowlist_patterns):
                continue
            matches.append(
                Match(
                    data_type=data_type,
                    value=value,
                    start=start,
                    end=end,
                    detector_name=self.name,
                    confidence=confidence,
                    reason=reason,
                )
            )

        if custom_rules and SensitiveDataType.CUSTOM in active_types:
            matches.extend(
                self._scan_custom_rules(text, custom_rules, allowlist_patterns, confidence_threshold)
            )

        if self._ai_plugin is not None:
            matches = self._ai_plugin.analyze(text, matches)

        matches.sort(key=lambda match: match.start)
        return self._rule_engine.deduplicate_overlaps(matches)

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
            compiled = self._rule_engine.compile_custom_pattern(rule.pattern)
            if compiled is None:
                continue
            for m in compiled.finditer(text):
                value = m.group(0)
                if not value or self._rule_engine.is_placeholder(value):
                    continue
                confidence = clamp_confidence(
                    rule.confidence + self._rule_engine.context_adjustment(text, m.start(), m.end())
                )
                if confidence < confidence_threshold:
                    continue
                if self._rule_engine.is_allowlisted(value, allowlist_patterns):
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

    def _score(
        self, data_type: SensitiveDataType, value: str, text: str, start: int, end: int
    ) -> tuple[float, str] | None:
        """Return (confidence, reason) for a raw match, or None to discard it as a false positive."""
        base = data_type_base_confidence(data_type)
        reason = f"Matches {data_type.value.replace('_', ' ')} pattern"

        if self._rule_engine.is_placeholder(value):
            return None

        if data_type == SensitiveDataType.CREDIT_CARD:
            if self._validation_engine.is_dummy_card(value) or not self._validation_engine.luhn(value):
                return None
            base = 0.9
            reason = "Valid card number (Luhn checksum passed)"

        elif data_type == SensitiveDataType.IBAN:
            if not self._validation_engine.iban(value):
                return None
            base = 0.95
            reason = "Valid IBAN (mod-97 checksum passed)"

        elif data_type == SensitiveDataType.IP_ADDRESS:
            if "." in value and not self._validation_engine.ipv4(value):
                return None
            is_routable = self._validation_engine.is_routable_ip(value)
            base = 0.8 if is_routable else 0.4
            reason = "Publicly routable IP address" if is_routable else "Private/loopback IP address"

        elif data_type == SensitiveDataType.JWT:
            if not self._validation_engine.jwt(value):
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

        elif data_type == SensitiveDataType.SENSITIVE_FILENAME:
            reason = "Mentions a filename that commonly stores private keys, credentials, or secrets"

        elif self._entropy_engine.is_high_entropy_type(data_type):
            scored = self._entropy_engine.score(value, base)
            if scored is None:
                return None
            base, reason = scored

        elif data_type == SensitiveDataType.PHONE_NUMBER:
            digits_only = "".join(ch for ch in value if ch.isdigit())
            if len(digits_only) < 7 or len(digits_only) > 15:
                return None

        elif data_type == SensitiveDataType.PERSONAL_NAME:
            reason = "Name mentioned in a self-introduction phrase"

        adjustment = self._rule_engine.context_adjustment(text, start, end)
        confidence = clamp_confidence(base + adjustment)
        if adjustment > 0:
            reason += " (confidence boosted by nearby sensitive keyword)"
        elif adjustment < 0:
            reason += " (confidence reduced — looks like example/placeholder context)"

        return confidence, reason
