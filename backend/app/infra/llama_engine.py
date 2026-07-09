"""Local Gemma-2B inference engine built on `llama-cpp-python`.

Design notes:

* The `llama_cpp` import is deferred to `load()` so the rest of the API can
  start, and `/health` + `/system` can still respond, even on a machine where
  the wheel hasn't been built yet (e.g. first-time setup before running
  `scripts/setup_arm.sh`).
* All performance knobs (`n_threads`, `n_batch`, `use_mmap`, `flash_attn`,
  `n_gpu_layers`) are read from `Settings` so ARM-specific tuning lives in one
  place (see `docs/ARM_OPTIMIZATION.md`).
* Output is coerced into strict JSON via a constrained prompt + a defensive
  parser, since Gemma-2B does not natively support function calling.
"""

from __future__ import annotations

import asyncio
import json
import re
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.core.logging import get_logger
from app.domain.enums import InferenceBackend

logger = get_logger(__name__)

_JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)

SYSTEM_PROMPT = (
    "You are a privacy-detection verifier running locally on the user's device. "
    "You receive a short text excerpt captured from the user's screen. "
    "Decide whether it contains sensitive information that could cause harm if leaked "
    "(credentials, financial data, personal identifiers, private keys, medical data). "
    "Respond with ONLY a single-line JSON object matching this schema, no prose, no markdown fences:\n"
    '{"is_sensitive": bool, "risk_level": "safe|low|medium|high|critical", '
    '"confidence": float (0-1), "reasoning": string (max 20 words), '
    '"suggested_action": "none|blur_screen|notify_user|lock_screen|close_application"}'
)


@dataclass(slots=True)
class InferenceResult:
    """Structured, validated output of a single verification call."""

    is_sensitive: bool
    risk_level: str
    confidence: float
    reasoning: str
    suggested_action: str
    tokens_generated: int
    latency_ms: float


@dataclass(slots=True)
class EngineStatus:
    loaded: bool
    backend: InferenceBackend
    model_path: str | None
    n_ctx: int
    n_threads: int
    tokens_per_second: float | None = None
    warmup_complete: bool = False


class LlamaEngine:
    """Thin, async-friendly wrapper around `llama_cpp.Llama`.

    `llama_cpp.Llama` is a blocking, GIL-bound C++ binding, so every call into
    it is dispatched through `asyncio.to_thread` to avoid stalling the FastAPI
    event loop (and therefore the WebSocket broadcast of live stats/alerts).
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._llm: Any = None
        self._model_path: Path | None = None
        self._lock = asyncio.Lock()
        self._last_tokens_per_second: float | None = None
        self._warmup_complete = False
        self._recent_latencies: list[float] = []

    @property
    def is_loaded(self) -> bool:
        return self._llm is not None

    def status(self) -> EngineStatus:
        return EngineStatus(
            loaded=self.is_loaded,
            backend=InferenceBackend.LLAMA_CPP if self.is_loaded else InferenceBackend.NONE,
            model_path=str(self._model_path) if self._model_path else None,
            n_ctx=self._settings.n_ctx,
            n_threads=self._settings.n_threads,
            tokens_per_second=self._last_tokens_per_second,
            warmup_complete=self._warmup_complete,
        )

    async def load(self, model_path: Path) -> None:
        """Load (or reload) the GGUF model with ARM-friendly defaults, then warm it up."""
        async with self._lock:
            if self._llm is not None and self._model_path == model_path:
                return
            if not await asyncio.to_thread(model_path.exists):
                logger.warning(
                    "Model file not found at %s -- verification will fall back to heuristics-only. "
                    "See docs/INSTALL.md to download a GGUF model.",
                    model_path,
                )
                self._llm = None
                return

            def _load_sync() -> Any:
                from llama_cpp import Llama  # deferred import: optional heavy dependency

                return Llama(
                    model_path=str(model_path),
                    n_ctx=self._settings.n_ctx,
                    n_threads=self._settings.n_threads,
                    n_batch=self._settings.n_batch,
                    n_gpu_layers=self._settings.n_gpu_layers,
                    use_mmap=self._settings.use_mmap,
                    use_mlock=self._settings.use_mlock,
                    flash_attn=self._settings.flash_attention,
                    verbose=False,
                )

            started = time.monotonic()
            self._llm = await asyncio.to_thread(_load_sync)
            self._model_path = model_path
            logger.info("Loaded model %s in %.2fs", model_path.name, time.monotonic() - started)
            await self._warmup()

    async def unload(self) -> None:
        async with self._lock:
            self._llm = None
            self._model_path = None
            self._warmup_complete = False

    async def _warmup(self) -> None:
        """Run a throwaway inference so the first real request isn't penalized by
        cold-start costs (page faults from mmap, thread pool spin-up, KV cache alloc)."""
        if self._llm is None:
            return
        try:
            await self._generate_raw("Warm-up.", max_tokens=4)
            self._warmup_complete = True
            logger.info("Model warmup complete")
        except Exception:  # noqa: BLE001
            logger.exception("Model warmup failed (non-fatal)")

    def _build_prompt(self, text_excerpt: str) -> str:
        truncated = truncate_to_context(text_excerpt, max_chars=self._settings.n_ctx * 3)
        return (
            f"<start_of_turn>system\n{SYSTEM_PROMPT}<end_of_turn>\n"
            f'<start_of_turn>user\nText excerpt:\n"""\n{truncated}\n"""<end_of_turn>\n'
            f"<start_of_turn>model\n"
        )

    async def _generate_raw(self, prompt: str, max_tokens: int) -> str:
        if self._llm is None:
            raise RuntimeError("Model is not loaded")

        def _run() -> str:
            output = self._llm(
                prompt,
                max_tokens=max_tokens,
                temperature=self._settings.__dict__.get("temperature", 0.1),
                stop=["<end_of_turn>"],
                echo=False,
            )
            return output["choices"][0]["text"]

        return await asyncio.to_thread(_run)

    async def verify(self, text_excerpt: str, max_tokens: int = 200) -> InferenceResult:
        """Run one non-streaming verification pass and return parsed structured output."""
        if self._llm is None:
            return _heuristic_fallback_result()

        prompt = self._build_prompt(text_excerpt)
        started = time.monotonic()
        raw = await self._generate_raw(prompt, max_tokens=max_tokens)
        latency_ms = (time.monotonic() - started) * 1000

        parsed = _parse_json_response(raw)
        tokens_generated = max(1, len(raw.split()))
        self._last_tokens_per_second = tokens_generated / max(latency_ms / 1000, 1e-6)

        return InferenceResult(
            is_sensitive=parsed.get("is_sensitive", False),
            risk_level=parsed.get("risk_level", "low"),
            confidence=float(parsed.get("confidence", 0.5)),
            reasoning=str(parsed.get("reasoning", ""))[:200],
            suggested_action=parsed.get("suggested_action", "none"),
            tokens_generated=tokens_generated,
            latency_ms=latency_ms,
        )

    async def verify_streaming(self, text_excerpt: str, max_tokens: int = 200) -> AsyncIterator[str]:
        """Stream raw model tokens as they're generated (used by streaming API/WS endpoints)."""
        if self._llm is None:
            yield json.dumps(_heuristic_fallback_result().__dict__)
            return

        prompt = self._build_prompt(text_excerpt)

        def _stream_sync():
            return self._llm(
                prompt,
                max_tokens=max_tokens,
                temperature=self._settings.__dict__.get("temperature", 0.1),
                stop=["<end_of_turn>"],
                stream=True,
                echo=False,
            )

        stream = await asyncio.to_thread(_stream_sync)
        loop = asyncio.get_event_loop()
        iterator = iter(stream)
        while True:
            chunk = await loop.run_in_executor(None, _safe_next, iterator)
            if chunk is _STOP:
                break
            yield chunk["choices"][0]["text"]


_STOP = object()


def _safe_next(iterator: Any) -> Any:
    try:
        return next(iterator)
    except StopIteration:
        return _STOP


def truncate_to_context(text: str, max_chars: int) -> str:
    """Automatically truncate OCR text so the prompt never exceeds the model's context window.

    Keeps the tail of the text (most recently captured content is usually most
    relevant) rather than the head.
    """
    if len(text) <= max_chars:
        return text
    return "...(truncated)...\n" + text[-max_chars:]


def _parse_json_response(raw: str) -> dict[str, Any]:
    """Defensively extract a JSON object from raw model output.

    Small local models occasionally wrap JSON in markdown fences or add a
    trailing sentence; this recovers the object rather than failing closed.
    """
    match = _JSON_BLOCK_RE.search(raw)
    if not match:
        return {}
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        logger.debug("Failed to parse model JSON output: %s", raw[:200])
        return {}


def _heuristic_fallback_result() -> InferenceResult:
    """Used when no model is loaded -- callers still get a well-formed result object
    so the rest of the pipeline (risk scoring, history, WS broadcast) is unaffected."""
    return InferenceResult(
        is_sensitive=False,
        risk_level="low",
        confidence=0.0,
        reasoning="LLM unavailable; heuristic-only mode.",
        suggested_action="none",
        tokens_generated=0,
        latency_ms=0.0,
    )
