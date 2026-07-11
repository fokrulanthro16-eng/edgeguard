"""Regex Engine plugin: compiled pattern matching per sensitive-data category.

Wraps the compiled patterns in `app.detectors.regex_patterns` behind a plugin
interface so the Core Engine depends on a named component rather than a
module-level dict.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

from app.detectors.regex_patterns import PATTERNS
from app.domain.enums import SensitiveDataType
from app.plugins.base import EnginePlugin


class RegexEngine(EnginePlugin):
    """Runs compiled regular expressions over text for each enabled category."""

    name = "regex_engine"

    def supported_types(self) -> set[SensitiveDataType]:
        return set(PATTERNS.keys())

    def pattern_for(self, data_type: SensitiveDataType) -> re.Pattern[str] | None:
        return PATTERNS.get(data_type)

    def iter_matches(self, text: str, data_type: SensitiveDataType) -> Iterator[re.Match[str]]:
        """Yield every regex match for `data_type` found in `text`."""
        pattern = self.pattern_for(data_type)
        if pattern is None:
            return
        yield from pattern.finditer(text)

    def compile_custom(self, pattern: str) -> re.Pattern[str] | None:
        """Compile a user-supplied regex, returning None if it is invalid."""
        try:
            return re.compile(pattern)
        except re.error:
            return None
