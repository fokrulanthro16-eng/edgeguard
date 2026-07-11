"""EdgeGuard's plugin-based privacy engine.

The detection pipeline is decomposed into named, independently testable
engine plugins, each responsible for one concern:

- `CoreEngine`         -- orchestrates the other plugins (`app/detectors/pii_detector.py`)
- `RegexEngine`        -- compiled pattern matching per sensitive-data category
- `EntropyEngine`      -- Shannon-entropy scoring for secret-like strings
- `ValidationEngine`   -- structural/checksum validation (Luhn, IBAN, JWT, IPv4)
- `RuleEngine`         -- context scoring, allowlists, custom rules, risk mapping
- `OcrPlugin`          -- screen/webcam frame -> text (`app/services/ocr_service.py`)
- `HistoryEnginePlugin`     -- detection persistence (`app/services/history_service.py`)
- `NotificationEnginePlugin` -- WebSocket alert delivery (`app/api/websocket_manager.py`)
- `AIPlugin`           -- reserved interface for a future on-device ML plugin; no
  implementation ships, so the architecture can add one later without changes
  elsewhere.

Every plugin implements `EnginePlugin` (`app/plugins/base.py`), giving the
system a single, consistent extension point.
"""

from __future__ import annotations
