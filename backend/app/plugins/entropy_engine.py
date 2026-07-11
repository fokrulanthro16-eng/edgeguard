"""Entropy Engine plugin: Shannon-entropy scoring for secret-like strings.

Random secrets (API keys, tokens) exhibit high entropy (~4.0-6.0 bits/char for
base62/base64 alphabets) while placeholder text or natural language scores
much lower. This is the key signal for suppressing false positives like
`api_key = "your_api_key_here"`.
"""

from __future__ import annotations

from app.detectors.heuristics import shannon_entropy
from app.domain.enums import SensitiveDataType
from app.plugins.base import EnginePlugin

MIN_ENTROPY_BITS = 2.8

HIGH_ENTROPY_TYPES = {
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
    SensitiveDataType.AUTHORIZATION_HEADER,
}


class EntropyEngine(EnginePlugin):
    """Computes and thresholds Shannon entropy for high-entropy data types."""

    name = "entropy_engine"

    def entropy(self, value: str) -> float:
        return shannon_entropy(value)

    def is_high_entropy_type(self, data_type: SensitiveDataType) -> bool:
        return data_type in HIGH_ENTROPY_TYPES

    def score(self, value: str, base_confidence: float) -> tuple[float, str] | None:
        """Return an (confidence, reason) boost for a high-entropy secret, or
        None if `value` doesn't clear the minimum entropy bar (a likely
        placeholder such as "your_api_key_here")."""
        entropy = self.entropy(value)
        if entropy < MIN_ENTROPY_BITS:
            return None
        boosted = min(1.0, base_confidence + min(0.1, (entropy - MIN_ENTROPY_BITS) * 0.05))
        return boosted, f"High-entropy secret-like string ({entropy:.1f} bits/char)"
