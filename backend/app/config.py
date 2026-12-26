"""Application configuration via Pydantic v2 BaseSettings."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    DB_PATH: Path = BACKEND_ROOT / "data" / "sentinel.db"
    POLICIES_PATH: Path = BACKEND_ROOT / "guardrails" / "policies.yaml"
    ENABLE_LLM_INPUT_GUARD: bool = False
    CORS_ORIGINS: str = ""

    def get_cors_origins(self) -> list[str]:
        base = [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "https://sentinel-mcp-delta.vercel.app",
        ]
        extra_raw = os.getenv("CORS_ORIGINS", self.CORS_ORIGINS)
        extras = [o.strip().rstrip("/") for o in extra_raw.split(",") if o.strip()]
        seen: set[str] = set()
        result: list[str] = []
        for origin in base + extras:
            if origin not in seen:
                seen.add(origin)
                result.append(origin)
        return result


settings = Settings()


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    if db_path is not None:
        return Path(db_path).expanduser().resolve()
    env_db = os.getenv("DB_PATH", "").strip()
    if env_db:
        return Path(env_db).expanduser().resolve()
    return Path(settings.DB_PATH).expanduser().resolve()


def resolve_gemini_api_key() -> str:
    raw = os.getenv("GEMINI_API_KEY")
    if raw is not None:
        return raw.strip()
    return settings.GEMINI_API_KEY.strip()


def resolve_gemini_model() -> str:
    raw = os.getenv("GEMINI_MODEL")
    if raw is not None and raw.strip():
        return raw.strip()
    return settings.GEMINI_MODEL.strip() or "gemini-2.5-flash"


def resolve_enable_llm_input_guard() -> bool:
    raw = os.getenv("ENABLE_LLM_INPUT_GUARD")
    if raw is not None:
        return raw.strip().lower() in {"1", "true", "yes", "on"}
    return bool(settings.ENABLE_LLM_INPUT_GUARD)
