"""Heuristic scoring helpers used to refine raw regex matches.

These functions add signal beyond "did the pattern match": Shannon entropy
for distinguishing real secrets from placeholder-like strings (`your_api_key_here`),
keyword proximity boosting, and simple denylists for common false positives.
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
    return bool(re.fullmatch(r"[x]{6,}", lowered) or re.fullmatch(r"0{6,}", lowered))


def keyword_proximity_boost(
    text: str, match_start: int, keywords: tuple[str, ...], window: int = 40
) -> float:
    """Return a small confidence boost (0.0-0.15) if a keyword appears near the match."""
    left = max(0, match_start - window)
    context = text[left:match_start].lower()
    for kw in keywords:
        if kw in context:
            return 0.15
    return 0.0


def risk_level_for(data_type: SensitiveDataType, confidence: float) -> RiskLevel:
    """Map a (data type, confidence) pair to a coarse risk level for UI display."""
    critical_types = {
        SensitiveDataType.PRIVATE_KEY,
        SensitiveDataType.SSH_KEY,
        SensitiveDataType.AWS_KEY,
        SensitiveDataType.AZURE_KEY,
        SensitiveDataType.PASSWORD,
        SensitiveDataType.CRYPTO_WALLET,
        SensitiveDataType.BANK_ACCOUNT,
        SensitiveDataType.IBAN,
        SensitiveDataType.CREDIT_CARD,
        SensitiveDataType.NATIONAL_ID,
        SensitiveDataType.PASSPORT_NUMBER,
    }
    high_types = {
        SensitiveDataType.API_KEY,
        SensitiveDataType.OAUTH_TOKEN,
        SensitiveDataType.JWT,
        SensitiveDataType.SOURCE_CODE_SECRET,
        SensitiveDataType.DRIVING_LICENSE,
        SensitiveDataType.MEDICAL_INFO,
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
