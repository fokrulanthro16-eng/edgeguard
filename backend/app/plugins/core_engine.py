"""Core Engine: the orchestration point of the plugin-based privacy engine.

Concretely implemented by `PiiDetector` (`app.detectors.pii_detector`), which
composes the `RegexEngine`, `EntropyEngine`, `ValidationEngine`, and
`RuleEngine` plugins and exposes the optional, currently-unimplemented
`AIPlugin` extension point. Re-exported here under the `CoreEngine` name so
callers can depend on the plugin-architecture vocabulary without reaching
into the `detectors` package.
"""

from __future__ import annotations

from app.detectors.pii_detector import PiiDetector as CoreEngine

__all__ = ["CoreEngine"]
