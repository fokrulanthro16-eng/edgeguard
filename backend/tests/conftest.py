"""Shared pytest fixtures for EdgeGuard backend tests.

Tests never touch a real screen or camera, and there is no model file to fake
-- the whole detection engine is deterministic regex + heuristics, so the
suite runs in well under a second in CI on any machine (including ARM runners).
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

# Redirect all persistence paths into an ephemeral temp directory *before*
# `app.core.config` is ever imported, so importing `app.main` in the
# integration tests never reads or writes the real backend/data directory on
# the developer's machine.
_TEST_DATA_DIR = Path(tempfile.mkdtemp(prefix="edgeguard-test-"))
os.environ.setdefault("EDGEGUARD_DATA_DIR", str(_TEST_DATA_DIR / "data"))
os.environ.setdefault("EDGEGUARD_SETTINGS_PATH", str(_TEST_DATA_DIR / "data" / "settings.json"))
os.environ.setdefault("EDGEGUARD_HISTORY_DB_PATH", str(_TEST_DATA_DIR / "data" / "history.sqlite3"))
os.environ.setdefault("EDGEGUARD_ENVIRONMENT", "test")

import pytest
from app.core.event_bus import EventBus
from app.detectors.pii_detector import PiiDetector
from app.domain.entities import AppSettings


class FakeHistoryRepository:
    """In-memory stand-in for `HistoryRepository`."""

    def __init__(self) -> None:
        self.saved: list = []

    def add(self, detection) -> None:
        self.saved.append(detection)

    def get(self, entity_id: str):
        return next((d for d in self.saved if d.id == entity_id), None)

    def list(self, limit: int = 100, offset: int = 0, risk_level=None, data_type=None):
        items = self.saved
        if risk_level is not None:
            items = [d for d in items if d.risk_level == risk_level]
        return list(reversed(items))[offset : offset + limit]

    def count(self) -> int:
        return len(self.saved)

    def clear(self) -> None:
        self.saved.clear()

    def close(self) -> None:
        pass


class FakeSettingsService:
    def __init__(self, settings: AppSettings | None = None) -> None:
        self._settings = settings or AppSettings()

    async def get(self) -> AppSettings:
        return self._settings

    async def update(self, **changes):
        from dataclasses import replace

        self._settings = replace(self._settings, **changes)
        return self._settings


@pytest.fixture
def event_bus() -> EventBus:
    return EventBus()


@pytest.fixture
def pii_detector() -> PiiDetector:
    return PiiDetector()


@pytest.fixture
def fake_history_repository() -> FakeHistoryRepository:
    return FakeHistoryRepository()


@pytest.fixture
def fake_settings_service() -> FakeSettingsService:
    return FakeSettingsService()


SAMPLE_TEXTS = {
    "email": "Please contact me at jane.doe@example.com for details.",
    "aws_key": "AWS credentials: AKIAIOSFODNN7EXAMPLE",
    "jwt": (
        "Session token: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIn0."
        "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    ),
    "credit_card": "Card number: 4532015112830366",
    "private_key": "-----BEGIN RSA PRIVATE KEY-----\nMIIEpAIBAAKCAQEA\n-----END RSA PRIVATE KEY-----",
    "google_api_key": "GOOGLE_API_KEY=AIzaSyD-9tSrke72PouQMnMX-a7eZSW0jkFMBWY",
    "github_token": "GITHUB_TOKEN=ghp_1234567890abcdefghij1234567890ABCDEF",
    "mac_address": "Device MAC address: 00:1A:2B:3C:4D:5E",
    "db_connection_string": "DATABASE_URL=postgres://admin:s3cr3tpass@db.internal:5432/prod",
    "env_secret": "STRIPE_API_KEY=zK9dQ2xM7pL4vC8wR3tY6nF1sB5jH0e",
    "url_with_secret": "See https://admin:hunter2@internal.example.com/dashboard for details.",
    "iban": "IBAN: DE89 3704 0044 0532 0130 00",
    "clean": "The weather today is sunny with a light breeze from the north.",
    "dummy_card": "Test card for the sandbox: 4111 1111 1111 1111",
    "placeholder_api_key": 'api_key = "your_api_key_here"',
    "authorization_header": (
        'curl -H "Authorization: Basic dXNlcjpwYXNzd29yZDEyMw==" https://internal.api/orders'
    ),
    "sensitive_filename": "Please back up your ~/.ssh/id_rsa and backend/.env before wiping the laptop.",
}
