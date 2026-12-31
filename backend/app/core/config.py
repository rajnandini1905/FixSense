"""Application configuration loaded from environment variables / .env file."""
from __future__ import annotations

import secrets
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "FixSense"
    APP_ENV: str = "development"
    DEBUG: bool = False

    # Default PostgreSQL URL (override via .env / Render DATABASE_URL)
    DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/fixsense"

    # Security
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 720  # 12 hours

    # Seeding / Bootstrap Admin (keep ENABLE_DEMO_SEED=false in production)
    ENABLE_DEMO_SEED: bool = False
    BOOTSTRAP_ADMIN_EMAIL: str = ""
    BOOTSTRAP_ADMIN_PASSWORD: str = ""
    BOOTSTRAP_ADMIN_NAME: str = "Apartment Manager"

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # ML configuration
    ML_CONFIDENCE_THRESHOLD: float = 0.45
    ML_ARTIFACTS_DIR: str = "ml/artifacts"

    # Recurring issue detection
    RECURRING_WINDOW_DAYS: int = 7
    RECURRING_SIMILARITY_THRESHOLD: float = 0.28

    # SLA escalation threshold
    STAFF_RESPONSE_SLA_DAYS: int = 3

    def model_post_init(self, __context) -> None:
        # Normalize Render/Heroku-style PostgreSQL URLs for SQLAlchemy 2.x + psycopg2
        url = (self.DATABASE_URL or "").strip()
        if url.startswith("postgres://"):
            object.__setattr__(self, "DATABASE_URL", "postgresql+psycopg2://" + url[len("postgres://"):])
        elif url.startswith("postgresql://") and "+psycopg2" not in url:
            object.__setattr__(self, "DATABASE_URL", "postgresql+psycopg2://" + url[len("postgresql://"):])

        # Require an explicit strong secret in production
        secret = (self.JWT_SECRET_KEY or "").strip()
        if self.APP_ENV.lower() == "production":
            if not secret or secret.startswith("CHANGE_ME") or len(secret) < 24:
                raise ValueError(
                    "JWT_SECRET_KEY must be explicitly set to a strong random value (24+ chars) in production."
                )
        elif not secret:
            object.__setattr__(self, "JWT_SECRET_KEY", secrets.token_urlsafe(48))

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip().rstrip("/") for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def ml_artifacts_path(self) -> Path:
        p = Path(self.ML_ARTIFACTS_DIR)
        if not p.is_absolute():
            p = BACKEND_DIR / p
        return p


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
