"""Typed environment configuration for the PromptCage backend."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

_BACKEND_ENV = Path(__file__).resolve().parent.parent / ".env"
load_dotenv()
if _BACKEND_ENV.is_file():
    load_dotenv(_BACKEND_ENV)


def _parse_origins(raw: str) -> list[str]:
    origins = [item.strip() for item in raw.split(",") if item.strip()]
    return origins or ["http://localhost:3000", "http://127.0.0.1:3000"]


def _parse_positive_int(env_key: str, default: int) -> int:
    raw = os.getenv(env_key, str(default)).strip()
    try:
        value = int(raw)
        return value if value > 0 else default
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Immutable application settings sourced from environment variables."""

    app_name: str = field(default_factory=lambda: os.getenv("APP_NAME", "PromptCage API"))
    app_version: str = field(default_factory=lambda: os.getenv("APP_VERSION", "0.1.0"))
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    gemini_api_key: str | None = field(
        default_factory=lambda: os.getenv("GEMINI_API_KEY") or None
    )
    gemini_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
    )
    allowed_origins: list[str] = field(
        default_factory=lambda: _parse_origins(
            os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
        )
    )
    max_request_bytes: int = field(
        default_factory=lambda: _parse_positive_int("MAX_REQUEST_BYTES", 16384)
    )
    max_input_chars: int = field(
        default_factory=lambda: _parse_positive_int("MAX_INPUT_CHARS", 4000)
    )
    rate_limit_per_minute: int = field(
        default_factory=lambda: _parse_positive_int("RATE_LIMIT_PER_MINUTE", 30)
    )


def get_settings() -> Settings:
    """Return a Settings snapshot reflecting the current environment."""
    return Settings()
