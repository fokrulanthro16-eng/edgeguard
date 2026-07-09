"""Prompt-prefix cache.

Every verification request shares an identical system prompt and few-shot
preamble; only the OCR'd text excerpt changes. Re-tokenizing and
re-processing that constant prefix on every call wastes CPU cycles that
matter a great deal on ARM edge devices. This module hashes the static
prefix and lets the inference engine skip redundant prompt-eval work via
llama.cpp's KV-cache reuse (`llama_kv_cache_seq_*`), which `LlamaEngine`
consults through `stable_prefix_key()`.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass


@dataclass(slots=True)
class CachedPrefix:
    key: str
    token_count: int


class PromptCache:
    """Tracks which static prompt prefixes have already been evaluated by the model.

    This does not store token arrays itself (llama.cpp owns the KV cache) --
    it is a lightweight bookkeeping layer so `LlamaEngine` knows whether it can
    reuse the existing KV cache state or must re-evaluate from scratch.
    """

    def __init__(self) -> None:
        self._known_prefixes: dict[str, CachedPrefix] = {}

    @staticmethod
    def fingerprint(prefix_text: str) -> str:
        """Stable content hash for a prompt prefix, used as the cache key."""
        return hashlib.sha256(prefix_text.encode("utf-8")).hexdigest()[:16]

    def is_warm(self, prefix_text: str) -> bool:
        return self.fingerprint(prefix_text) in self._known_prefixes

    def mark_warm(self, prefix_text: str, token_count: int) -> None:
        key = self.fingerprint(prefix_text)
        self._known_prefixes[key] = CachedPrefix(key=key, token_count=token_count)

    def clear(self) -> None:
        self._known_prefixes.clear()
