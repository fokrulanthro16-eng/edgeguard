"""Heuristic scoring helpers used to refine raw regex matches.

These functions add signal beyond "did the pattern match": Shannon entropy
for distinguishing real secrets from placeholder-like strings (`your_api_key_here`),
keyword-proximity context scoring (boost near "password:", demote near "example"),
and simple denylists for common false positives.
"""

from __future__ import annotations

import math
import re
from collections import Counter

from app.domain.enums import RiskLevel, SensitiveDataType

_PLACEHOLDER_TOKENS = {
    "example",
    "sample",
    "test",
    "dummy",
    "placeholder",
    "your_api_key_here",
    "xxxxxxxx",
    "00000000",
    "your-key-here",
    "changeme",
    "redacted",
    "n/a",
    "todo",
    "fixme",
    "foobar",
    "lorem",
    "localhost",
    "masked",
    "***",
    "REPLACE_ME",
}


def shannon_entropy(value: str) -> float:
    """Compute the Shannon entropy (bits/char) of `value`.

    Random secrets (API keys, tokens) exhibit high entropy (~4.0-6.0 bits/char
    for base62/base64 alphabets), while placeholder text or natural language
    scores much lower. This is the key signal for suppressing false positives
    like `api_key = "your_api_key_here"`.
    """
    if not value:
        return 0.0
    counts = Counter(value)
    length = len(value)
    return -sum((count / length) * math.log2(count / length) for count in counts.values())


def looks_like_placeholder(value: str) -> bool:
    """Return True if `value` matches a common placeholder/dummy-secret pattern."""
    lowered = value.lower().strip("'\" ")
    if lowered in _PLACEHOLDER_TOKENS:
        return True
    if re.fullmatch(r"[x*]{6,}", lowered) or re.fullmatch(r"0{6,}", lowered):
        return True
    return has_repeated_or_sequential_digits(value)


def has_repeated_or_sequential_digits(value: str) -> bool:
    """Return True for digit strings that are all-repeated (1111...) or sequential (1234...)."""
    digits = "".join(ch for ch in value if ch.isdigit())
    if len(digits) < 6:
        return False
    if len(set(digits)) == 1:
        return True
    ascending = "0123456789" * 2
    descending = "9876543210" * 2
    return bool(digits in ascending or digits in descending)


_CLAUSE_BOUNDARY = re.compile(r"[,;.\n]")


def _clip_to_clause(text: str, left: int, right: int, start: int, end: int) -> tuple[int, int]:
    """Shrink a `[left, right)` context window so it never crosses a clause
    boundary (comma, semicolon, period, newline) around the `[start, end)` match.

    Without this, a keyword that is part of one match's own value (e.g. the
    literal "EXAMPLE" inside the AWS placeholder key `AKIAIOSFODNN7EXAMPLE`)
    can leak into the context window of a *different*, unrelated match sitting
    a few dozen characters away on the same line, wrongly demoting or
    boosting its confidence.
    """
    left_chunk = text[left:start]
    boundary = None
    for left_match in _CLAUSE_BOUNDARY.finditer(left_chunk):
        boundary = left_match.end()
    if boundary is not None:
        left += boundary

    right_chunk = text[end:right]
    right_match = _CLAUSE_BOUNDARY.search(right_chunk)
    if right_match:
        right = end + right_match.start()

    return left, right


def keyword_proximity_boost(
    text: str, match_start: int, match_end: int, keywords: tuple[str, ...], window: int = 40
) -> float:
    """Return a small confidence boost (0.0-0.15) if a keyword appears near the match."""
    left = max(0, match_start - window)
    left, _ = _clip_to_clause(text, left, match_start, match_start, match_end)
    context = text[left:match_start].lower()
    for kw in keywords:
        if kw in context:
            return 0.15
    return 0.0


_BOOST_KEYWORDS = (
    "password",
    "secret",
    "token",
    "api key",
    "api_key",
    "private key",
    "authorization",
    "bearer",
    "account",
    "passport",
    "national id",
    "card number",
    "cvv",
    "expiry",
    "database url",
    "connection string",
)

_DEMOTE_KEYWORDS = (
    "example",
    "sample",
    "documentation",
    "placeholder",
    "localhost",
    "127.0.0.1",
    "test fixture",
    "fixture",
    "dummy",
    "masked",
    "xxxx",
    "****",
)


def context_score_adjustment(text: str, start: int, end: int, window: int = 50) -> float:
    """Return a confidence adjustment in [-0.3, 0.2] based on nearby keywords.

    Looks at a window of text surrounding the match on both sides: boosts
    confidence when a sensitivity-signaling keyword (password, secret, bearer,
    ...) appears nearby, and demotes it when a documentation/placeholder
    signal (example, localhost, fixture, ...) appears nearby.
    """
    left = max(0, start - window)
    right = min(len(text), end + window)
    left, right = _clip_to_clause(text, left, right, start, end)
    context = text[left:right].lower()

    for kw in _DEMOTE_KEYWORDS:
        if kw in context:
            return -0.3
    for kw in _BOOST_KEYWORDS:
        if kw in context:
            return 0.2
    return 0.0


def risk_level_for(data_type: SensitiveDataType, confidence: float) -> RiskLevel:
    """Map a (data type, confidence) pair to a coarse risk level for UI display."""
    critical_types = {
        SensitiveDataType.PRIVATE_KEY,
        SensitiveDataType.SSH_KEY,
        SensitiveDataType.AWS_KEY,
        SensitiveDataType.AZURE_KEY,
        SensitiveDataType.GOOGLE_API_KEY,
        SensitiveDataType.GITHUB_TOKEN,
        SensitiveDataType.PASSWORD,
        SensitiveDataType.CRYPTO_WALLET,
        SensitiveDataType.BANK_ACCOUNT,
        SensitiveDataType.IBAN,
        SensitiveDataType.CREDIT_CARD,
        SensitiveDataType.NATIONAL_ID,
        SensitiveDataType.PASSPORT_NUMBER,
        SensitiveDataType.DB_CONNECTION_STRING,
        SensitiveDataType.ENV_SECRET,
        SensitiveDataType.URL_WITH_SECRET,
        SensitiveDataType.AUTHORIZATION_HEADER,
    }
    high_types = {
        SensitiveDataType.API_KEY,
        SensitiveDataType.OAUTH_TOKEN,
        SensitiveDataType.BEARER_TOKEN,
        SensitiveDataType.JWT,
        SensitiveDataType.SOURCE_CODE_SECRET,
        SensitiveDataType.DRIVING_LICENSE,
        SensitiveDataType.MEDICAL_INFO,
        SensitiveDataType.SENSITIVE_FILENAME,
    }

    if confidence < 0.4:
        return RiskLevel.LOW
    if data_type in critical_types and confidence >= 0.6:
        return RiskLevel.CRITICAL
    if data_type in high_types and confidence >= 0.55:
        return RiskLevel.HIGH
    if confidence >= 0.7:
        return RiskLevel.MEDIUM
    return RiskLevel.LOW


_RISK_ORDER = [RiskLevel.SAFE, RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL]


def max_risk(levels: list[RiskLevel]) -> RiskLevel:
    """Return the highest-severity risk level from a list, defaulting to SAFE."""
    if not levels:
        return RiskLevel.SAFE
    return max(levels, key=_RISK_ORDER.index)
