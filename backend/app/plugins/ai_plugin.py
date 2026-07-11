"""Future AI Plugin interface -- reserved, unimplemented by design.

EdgeGuard v2 is fully deterministic: no LLM, no downloadable model, no cloud
API, no ML runtime of any kind. This interface exists purely so that a future
on-device ML model (should one ever prove viable on the target hardware)
could plug into the Core Engine to re-score or escalate ambiguous matches --
*without* changing `CoreEngine`, `DetectionService`, or any other part of the
architecture. Nothing implements it today, and nothing in the app
constructs, calls, or depends on an implementation.

The Core Engine's `ai_plugin` slot defaults to `None` and is never invoked.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from app.domain.entities import Match


@runtime_checkable
class AIPlugin(Protocol):
    """Contract a future ML-based detection plugin would need to satisfy."""

    name: str

    def analyze(self, text: str, matches: list[Match]) -> list[Match]:
        """Re-score or add to `matches` found by the deterministic engines.

        Implementations must return a list of `Match` (never raise on
        unavailable hardware/model state) and must not perform any network
        I/O -- consistent with EdgeGuard's fully-offline guarantee.
        """
        ...
