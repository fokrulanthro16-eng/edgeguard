"""Centralized application configuration.

All configuration is sourced from environment variables (optionally via a
local `.env` file) through a single Pydantic v2 `Settings` object. Nothing in
EdgeGuard ever calls out to the network to fetch configuration, and no
telemetry endpoints exist anywhere in this file by design.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Process-wide configuration, loaded once and cached via `get_settings()`."""

    model_config = SettingsConfigDict(
        env_prefix="EDGEGUARD_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Application ---
    app_name: str = "EdgeGuard"
    environment: str = Field(default="development")
    debug: bool = Field(default=False)
    host: str = Field(default="127.0.0.1")
    port: int = Field(default=8000)

    # --- Security ---
    cors_allowed_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )
    rate_limit_requests_per_minute: int = Field(default=120)
    api_key: str | None = Field(default=None, description="Optional local-only shared secret.")

    # --- Storage ---
    data_dir: Path = Field(default=BACKEND_ROOT / "data")
    history_db_path: Path = Field(default=BACKEND_ROOT / "data" / "history.sqlite3")
    settings_path: Path = Field(default=BACKEND_ROOT / "data" / "settings.json")

    # --- Model / Inference ---
    models_dir: Path = Field(default=BACKEND_ROOT / "models")
    default_model_filename: str = Field(default="gemma-2b-it-q4_k_m.gguf")
    n_gpu_layers: int = Field(default=0, description="0 forces pure-CPU inference (ARM-safe default).")
    n_ctx: int = Field(default=2048)
    n_threads: int = Field(default=4)
    n_batch: int = Field(default=256)
    use_mmap: bool = Field(default=True)
    use_mlock: bool = Field(default=False)
    flash_attention: bool = Field(default=True)

    # --- Monitoring ---
    default_monitor_interval_ms: int = Field(default=500)
    ocr_language: str = Field(default="eng")
    max_ocr_text_chars: int = Field(default=6000)

    # --- Logging ---
    log_level: str = Field(default="INFO")
    log_json: bool = Field(default=False)

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide `Settings` singleton (cached for process lifetime)."""
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.models_dir.mkdir(parents=True, exist_ok=True)
    return settings
