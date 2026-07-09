"""Shared pytest fixtures for EdgeGuard backend tests.

Tests never touch a real screen, camera, or GGUF model -- everything that
would require hardware or a multi-GB model file is faked, so the suite runs
in well under a second in CI on any machine (including ARM runners).
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

# Redirect all persistence + model paths into an ephemeral temp directory
# *before* `app.core.config` is ever imported, so importing `app.main` in the
# integration tests never reads or writes the real backend/data or
# backend/models directories on the developer's machine.
_TEST_DATA_DIR = Path(tempfile.mkdtemp(prefix="edgeguard-test-"))
os.environ.setdefault("EDGEGUARD_DATA_DIR", str(_TEST_DATA_DIR / "data"))
os.environ.setdefault("EDGEGUARD_MODELS_DIR", str(_TEST_DATA_DIR / "models"))
os.environ.setdefault("EDGEGUARD_SETTINGS_PATH", str(_TEST_DATA_DIR / "data" / "settings.json"))
os.environ.setdefault("EDGEGUARD_HISTORY_DB_PATH", str(_TEST_DATA_DIR / "data" / "history.sqlite3"))
os.environ.setdefault("EDGEGUARD_ENVIRONMENT", "test")

import pytest
from app.core.event_bus import EventBus
from app.detectors.pii_detector import PiiDetector
from app.domain.entities import AppSettings
from app.domain.enums import RiskLevel, SuggestedAction
from app.infra.llama_engine import InferenceResult


class FakeLlmService:
    """A stand-in for `LlmService` that never loads a real model."""

    def __init__(self, verified_risk: RiskLevel = RiskLevel.HIGH, confidence: float = 0.9) -> None:
        self.is_ready = True
        self._verified_risk = verified_risk
        self._confidence = confidence
        self.calls: list[str] = []

    async def verify_text(self, text: str, use_cache: bool = True) -> InferenceResult:
        self.calls.append(text)
        return InferenceResult(
            is_sensitive=True,
            risk_level=self._verified_risk.value,
            confidence=self._confidence,
            reasoning="Fake verification for testing.",
            suggested_action=SuggestedAction.NOTIFY_USER.value,
            tokens_generated=8,
            latency_ms=1.0,
        )

    def engine_status(self):
        from app.domain.enums import InferenceBackend
        from app.infra.llama_engine import EngineStatus

        return EngineStatus(
            loaded=True, backend=InferenceBackend.LLAMA_CPP, model_path="fake.gguf", n_ctx=2048, n_threads=4
        )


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
def fake_llm_service() -> FakeLlmService:
    return FakeLlmService()


@pytest.fixture
def fake_settings_service() -> FakeSettingsService:
    return FakeSettingsService()


SAMPLE_TEXTS = {
    "email": "Please contact me at jane.doe@example.com for details.",
    "aws_key": "AWS credentials: AKIAIOSFODNN7EXAMPLE",
    "jwt": (
        "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIn0."
        "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    ),
    "credit_card": "Card number: 4532015112830366",
    "private_key": "-----BEGIN RSA PRIVATE KEY-----\nMIIEpAIBAAKCAQEA\n-----END RSA PRIVATE KEY-----",
    "clean": "The weather today is sunny with a light breeze from the north.",
}
