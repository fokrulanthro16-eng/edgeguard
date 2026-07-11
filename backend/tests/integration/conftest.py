"""Fixtures for API integration tests: a real FastAPI app + real (lifespan-managed)
container, but pointed at ephemeral temp-directory storage (see root conftest.py).
There is no model to load -- the detection engine is deterministic regex +
heuristics, so every test runs the exact same code path the production app does."""

from __future__ import annotations

import pytest
from app.core.di import get_container
from app.domain.entities import AppSettings
from app.main import app
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """Yield a `TestClient` backed by a freshly-constructed `Container` for each
    test.

    `get_container()` is a process-wide `lru_cache` singleton by design (the
    real app only ever constructs one). But each test's `TestClient` enters
    and exits the full app lifespan, and `Container.shutdown()` permanently
    closes the SQLite connection -- reusing the same cached `Container`
    across tests would mean every test after the first one operates on a
    closed database. Clearing the cache before each test forces a new
    `Container` (and a fresh connection to the same on-disk SQLite file) to
    be built, giving true per-test isolation while still exercising the real
    startup/shutdown lifecycle.
    """
    get_container.cache_clear()
    container = get_container()
    container.settings_repository.save(AppSettings())
    container.history_repository.clear()
    with TestClient(app) as test_client:
        yield test_client
    get_container.cache_clear()
