"""Detector interfaces shared by all sensitive-data detection strategies."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.entities import CustomRule, Match
from app.domain.enums import SensitiveDataType


class Detector(ABC):
    """A strategy that scans raw text for a specific family of sensitive data."""

    name: str = "base"

    @abstractmethod
    def detect(
        self,
        text: str,
        *,
        enabled_types: set[SensitiveDataType] | None = None,
        custom_rules: list[CustomRule] | None = None,
        allowlist_patterns: list[str] | None = None,
        confidence_threshold: float = 0.0,
    ) -> list[Match]:
        """Return every match this detector finds in `text`.

        `enabled_types`, `custom_rules`, `allowlist_patterns`, and
        `confidence_threshold` let callers pass live per-call settings
        overrides rather than baking them into the detector at construction.
        """
        raise NotImplementedError


def clamp_confidence(value: float) -> float:
    """Clamp a confidence score into the valid [0.0, 1.0] range."""
    return max(0.0, min(1.0, value))


def data_type_base_confidence(data_type: SensitiveDataType) -> float:
    """Return a reasonable prior confidence for a data type before context adjustments.

    High-entropy structured formats (JWTs, AWS keys, IBANs) are essentially
    unambiguous once the pattern matches, so they start near 1.0. Looser
    categories (personal names, generic phone numbers) start lower because
    the regex alone produces more false positives.
    """
    high_confidence = {
        SensitiveDataType.JWT,
        SensitiveDataType.AWS_KEY,
        SensitiveDataType.AZURE_KEY,
        SensitiveDataType.GOOGLE_API_KEY,
        SensitiveDataType.GITHUB_TOKEN,
        SensitiveDataType.PRIVATE_KEY,
        SensitiveDataType.SSH_KEY,
        SensitiveDataType.IBAN,
        SensitiveDataType.CRYPTO_WALLET,
        SensitiveDataType.EMAIL,
        SensitiveDataType.DB_CONNECTION_STRING,
        SensitiveDataType.URL_WITH_SECRET,
        SensitiveDataType.MAC_ADDRESS,
    }
    medium_confidence = {
        SensitiveDataType.CREDIT_CARD,
        SensitiveDataType.API_KEY,
        SensitiveDataType.BANK_ACCOUNT,
        SensitiveDataType.PASSPORT_NUMBER,
        SensitiveDataType.NATIONAL_ID,
        SensitiveDataType.DRIVING_LICENSE,
        SensitiveDataType.OAUTH_TOKEN,
        SensitiveDataType.BEARER_TOKEN,
        SensitiveDataType.SOURCE_CODE_SECRET,
        SensitiveDataType.ENV_SECRET,
        SensitiveDataType.PASSWORD,
        SensitiveDataType.AUTHORIZATION_HEADER,
    }
    if data_type == SensitiveDataType.SENSITIVE_FILENAME:
        return 0.6
    if data_type in high_confidence:
        return 0.95
    if data_type in medium_confidence:
        return 0.75
    return 0.6
