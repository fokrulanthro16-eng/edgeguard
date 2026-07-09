"""SQLite-backed persistence for detection history.

SQLite is used (rather than a heavier database) because EdgeGuard is a
single-user, single-process local application -- a single file on disk that
requires zero external services fits the "no cloud, fully offline" mandate
perfectly. All matched values are stored redacted; only metadata needed for
the UI (type, risk, confidence, excerpt) is retained in full.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from app.core.logging import get_logger
from app.domain.entities import Detection, Match
from app.domain.enums import MonitorSource, RiskLevel, SensitiveDataType, SuggestedAction

logger = get_logger(__name__)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS detections (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    source TEXT NOT NULL,
    matches_json TEXT NOT NULL,
    raw_text_excerpt TEXT NOT NULL,
    risk_level TEXT NOT NULL,
    confidence REAL NOT NULL,
    suggested_action TEXT NOT NULL,
    llm_verified INTEGER NOT NULL,
    llm_reasoning TEXT,
    monitor_ref TEXT
);
CREATE INDEX IF NOT EXISTS idx_detections_created_at ON detections (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_detections_risk_level ON detections (risk_level);
"""


class HistoryRepository:
    """CRUD access to the `detections` table."""

    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def add(self, detection: Detection) -> None:
        matches_payload = [
            {
                "data_type": m.data_type.value,
                "value_redacted": m.redacted(),
                "start": m.start,
                "end": m.end,
                "detector_name": m.detector_name,
                "confidence": m.confidence,
            }
            for m in detection.matches
        ]
        with self._conn:
            self._conn.execute(
                """INSERT INTO detections
                   (id, created_at, source, matches_json, raw_text_excerpt, risk_level,
                    confidence, suggested_action, llm_verified, llm_reasoning, monitor_ref)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    detection.id,
                    detection.created_at.isoformat(),
                    detection.source.value,
                    json.dumps(matches_payload),
                    detection.raw_text_excerpt,
                    detection.risk_level.value,
                    detection.confidence,
                    detection.suggested_action.value,
                    int(detection.llm_verified),
                    detection.llm_reasoning,
                    detection.monitor_ref,
                ),
            )

    def get(self, entity_id: str) -> Detection | None:
        row = self._conn.execute("SELECT * FROM detections WHERE id = ?", (entity_id,)).fetchone()
        return _row_to_detection(row) if row else None

    def list(
        self,
        limit: int = 100,
        offset: int = 0,
        risk_level: RiskLevel | None = None,
        data_type: SensitiveDataType | None = None,
    ) -> list[Detection]:
        query = "SELECT * FROM detections"
        clauses: list[str] = []
        params: list[object] = []

        if risk_level is not None:
            clauses.append("risk_level = ?")
            params.append(risk_level.value)
        if data_type is not None:
            clauses.append("matches_json LIKE ?")
            params.append(f'%"{data_type.value}"%')

        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = self._conn.execute(query, params).fetchall()
        return [_row_to_detection(row) for row in rows]

    def count(self) -> int:
        return self._conn.execute("SELECT COUNT(*) FROM detections").fetchone()[0]

    def clear(self) -> None:
        with self._conn:
            self._conn.execute("DELETE FROM detections")

    def prune_older_than(self, cutoff_iso: str) -> int:
        """Delete detections older than `cutoff_iso`; returns the number of rows removed."""
        with self._conn:
            cursor = self._conn.execute("DELETE FROM detections WHERE created_at < ?", (cutoff_iso,))
            return cursor.rowcount

    def close(self) -> None:
        self._conn.close()


def _row_to_detection(row: sqlite3.Row) -> Detection:
    from datetime import datetime

    matches_raw = json.loads(row["matches_json"])
    matches = [
        Match(
            data_type=SensitiveDataType(m["data_type"]),
            value=m["value_redacted"],
            start=m["start"],
            end=m["end"],
            detector_name=m["detector_name"],
            confidence=m["confidence"],
        )
        for m in matches_raw
    ]
    return Detection(
        id=row["id"],
        created_at=datetime.fromisoformat(row["created_at"]),
        source=MonitorSource(row["source"]),
        matches=matches,
        raw_text_excerpt=row["raw_text_excerpt"],
        risk_level=RiskLevel(row["risk_level"]),
        confidence=row["confidence"],
        suggested_action=SuggestedAction(row["suggested_action"]),
        llm_verified=bool(row["llm_verified"]),
        llm_reasoning=row["llm_reasoning"],
        monitor_ref=row["monitor_ref"],
    )
