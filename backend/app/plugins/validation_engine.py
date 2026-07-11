"""Validation Engine plugin: structural/checksum validation beyond regex shape.

Wraps the Luhn, IBAN mod-97, JWT-structure, and IPv4-octet-range validators
in `app.detectors.regex_patterns` behind a plugin interface.
"""

from __future__ import annotations

from app.detectors.regex_patterns import (
    iban_check,
    is_dummy_card_number,
    is_routable_ip,
    is_valid_ipv4,
    jwt_structure_valid,
    luhn_check,
)
from app.plugins.base import EnginePlugin


class ValidationEngine(EnginePlugin):
    """Structural/checksum-level validation for formats that support it."""

    name = "validation_engine"

    def luhn(self, number: str) -> bool:
        return luhn_check(number)

    def is_dummy_card(self, number: str) -> bool:
        return is_dummy_card_number(number)

    def iban(self, value: str) -> bool:
        return iban_check(value)

    def ipv4(self, value: str) -> bool:
        return is_valid_ipv4(value)

    def is_routable_ip(self, ip: str) -> bool:
        return is_routable_ip(ip)

    def jwt(self, token: str) -> bool:
        return jwt_structure_valid(token)
