"""Shared interface implemented by every engine in the plugin-based privacy engine.

Any component that plugs into EdgeGuard's detection/notification pipeline --
built-in or future third-party -- implements `EnginePlugin`. Lifecycle hooks
are no-ops by default so simple, stateless plugins (like `RegexEngine`) need
not override them.
"""

from __future__ import annotations

from typing import ClassVar


class EnginePlugin:
    """Base class for a named, independently swappable pipeline component."""

    name: ClassVar[str] = "engine_plugin"

    def initialize(self) -> None:
        """Called once at process startup. Override to acquire resources."""

    def shutdown(self) -> None:
        """Called once at process shutdown. Override to release resources."""
