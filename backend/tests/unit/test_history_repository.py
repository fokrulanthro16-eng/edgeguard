"""Unit tests for the SQLite-backed `HistoryRepository`."""

from __future__ import annotations

from datetime import UTC

import pytest
from app.domain.entities import Detection, Match
from app.domain.enums import RiskLevel, SensitiveDataType
from app.repositories.history_repository import HistoryRepository


@pytest.fixture
def repository(tmp_path):
    repo = HistoryRepository(db_path=tmp_path / "history.sqlite3")
    yield repo
    repo.close()


def _make_detection(risk: RiskLevel = RiskLevel.HIGH) -> Detection:
    return Detection(
        matches=[
            Match(
                data_type=SensitiveDataType.EMAIL,
                value="test@example.com",
                start=0,
                end=16,
                detector_name="t",
            )
        ],
        risk_level=risk,
        confidence=0.9,
    )


def test_add_and_get_round_trip(repository):
    detection = _make_detection()
    repository.add(detection)
    fetched = repository.get(detection.id)
    assert fetched is not None
    assert fetched.risk_level == RiskLevel.HIGH
    assert fetched.matches[0].data_type == SensitiveDataType.EMAIL


def test_stored_match_value_is_redacted_not_raw(repository):
    detection = _make_detection()
    repository.add(detection)
    fetched = repository.get(detection.id)
    assert fetched.matches[0].value != "test@example.com"


def test_list_orders_newest_first(repository):
    first = _make_detection()
    second = _make_detection()
    repository.add(first)
    repository.add(second)
    items = repository.list(limit=10)
    assert items[0].id == second.id


def test_list_filters_by_risk_level(repository):
    repository.add(_make_detection(risk=RiskLevel.LOW))
    repository.add(_make_detection(risk=RiskLevel.CRITICAL))
    critical_only = repository.list(risk_level=RiskLevel.CRITICAL)
    assert len(critical_only) == 1
    assert critical_only[0].risk_level == RiskLevel.CRITICAL


def test_count_reflects_inserted_rows(repository):
    repository.add(_make_detection())
    repository.add(_make_detection())
    assert repository.count() == 2


def test_clear_removes_all_rows(repository):
    repository.add(_make_detection())
    repository.clear()
    assert repository.count() == 0


def test_prune_older_than_removes_old_rows(repository):
    from datetime import datetime, timedelta

    old = _make_detection()
    old.created_at = datetime.now(UTC) - timedelta(days=60)
    repository.add(old)
    repository.add(_make_detection())

    cutoff = (datetime.now(UTC) - timedelta(days=30)).isoformat()
    removed = repository.prune_older_than(cutoff)

    assert removed == 1
    assert repository.count() == 1
