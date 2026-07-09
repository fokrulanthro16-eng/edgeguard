"""Application service that orchestrates LLM verification, caching, and streaming.

Sits between `DetectionService` (which needs a verified risk assessment) and
`LlamaEngine` (the raw inference adapter). Owns cache lookups so the engine
itself stays a pure inference wrapper.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

from app.core.config import Settings
from app.core.logging import get_logger, redact
from app.infra.llama_engine import InferenceResult, LlamaEngine
from app.infra.prompt_cache import PromptCache
from app.infra.response_cache import ResponseCache

logger = get_logger(__name__)


class LlmService:
    """High-level API used by the rest of the app to obtain LLM verification results."""

    def __init__(
        self,
        engine: LlamaEngine,
        prompt_cache: PromptCache,
        response_cache: ResponseCache,
        settings: Settings,
    ) -> None:
        self._engine = engine
        self._prompt_cache = prompt_cache
        self._response_cache = response_cache
        self._settings = settings

    async def load_model(self, model_filename: str | None = None) -> bool:
        """Load the configured GGUF model. Returns True if a model is now loaded."""
        filename = model_filename or self._settings.default_model_filename
        path = Path(filename)
        if not path.is_absolute():
            path = self._settings.models_dir / path
        await self._engine.load(path)
        return self._engine.is_loaded

    async def unload_model(self) -> None:
        await self._engine.unload()

    @property
    def is_ready(self) -> bool:
        return self._engine.is_loaded

    async def verify_text(self, text: str, use_cache: bool = True) -> InferenceResult:
        """Return a verified risk assessment for `text`, using the response cache when possible."""
        if use_cache:
            cached = self._response_cache.get(text)
            if cached is not None:
                logger.debug("Response cache hit for excerpt: %s", redact(text))
                return InferenceResult(**cached)

        result = await self._engine.verify(text)

        if use_cache:
            self._response_cache.set(text, result.__dict__)

        return result

    async def verify_text_streaming(self, text: str) -> AsyncIterator[str]:
        """Stream raw model output tokens for `text` (bypasses the response cache)."""
        async for token in self._engine.verify_streaming(text):
            yield token

    def engine_status(self):
        return self._engine.status()
