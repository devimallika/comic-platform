"""Application configuration loaded from environment variables."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    APP_NAME: str = "ComicForge API"
    APP_VERSION: str = "1.0.0"
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALLOW_DEV_AUTH_BYPASS: bool = True
    BACKEND_PUBLIC_URL: str = "http://localhost:8000"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    LOCAL_STORAGE_DIR: str = "./local_storage"
    FONTS_DIR: str = "./fonts"

    # Database (Postgres via Supabase or local SQLite fallback)
    DATABASE_URL: str = "sqlite+aiosqlite:///./comic_platform.db"

    # Supabase
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_KEY: str = ""
    SUPABASE_STORAGE_BUCKET: str = "comic-images"

    # LLM Providers
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"

    # Image Generation Providers
    CF_ACCOUNT_ID: str = ""
    CF_API_TOKEN: str = ""
    CF_MODEL: str = "@cf/black-forest-labs/flux-1-schnell"
    CF_DAILY_IMAGE_LIMIT: int = 220
    AI_HORDE_API_KEY: str = "0000000000"
    AI_HORDE_TIMEOUT_SECONDS: int = 120

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def has_supabase(self) -> bool:
        return bool(
            self.SUPABASE_URL
            and "your-project" not in self.SUPABASE_URL
            and self.SUPABASE_SERVICE_KEY
            and not self.SUPABASE_SERVICE_KEY.startswith("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...")
        )

    @property
    def has_gemini(self) -> bool:
        return bool(self.GEMINI_API_KEY and self.GEMINI_API_KEY != "your-gemini-api-key")

    @property
    def has_groq(self) -> bool:
        return bool(self.GROQ_API_KEY and self.GROQ_API_KEY != "your-groq-api-key")

    @property
    def has_cloudflare(self) -> bool:
        return bool(
            self.CF_ACCOUNT_ID
            and self.CF_API_TOKEN
            and "your-cloudflare" not in self.CF_ACCOUNT_ID
            and "your-cloudflare" not in self.CF_API_TOKEN
        )

    @property
    def storage_path(self) -> Path:
        path = Path(self.LOCAL_STORAGE_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def async_database_url(self) -> str:
        url = self.DATABASE_URL.strip()
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+asyncpg://", 1)
        return url

    @property
    def is_sqlite(self) -> bool:
        return self.async_database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
