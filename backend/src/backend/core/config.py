from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# Anchor .env to the repo root (backend/), not the current working directory.
_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # === App ===
    app_name: str = "DevBridge"
    environment: Literal["development", "staging", "production", "test"] = "development"
    api_prefix: str = "/api/v1"
    debug: bool = False
    app_timezone: str = "Africa/Ghana/Accra"

    # === CORS ===
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]

    # === Database (REQUIRED) ===
    database_url: str
    db_echo: bool = False
    db_pool_size: int = 10
    db_max_overflow: int = 20

    # === Redis ===
    redis_url: str = "redis://localhost:6379/0"

    # === JWT (REQUIRED) ===
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 30
    password_reset_ttl_minutes: int = 30
    otp_ttl_minutes: int = 10

    # === Security ===
    bcrypt_rounds: int = 12
    max_login_attempts: int = 5
    lockout_minutes: int = 15

    # === Judge0 ===
    judge0_url: str = "https://judge0-ce.p.rapidapi.com"
    judge0_key: str = ""
    judge0_host: str = "judge0-ce.p.rapidapi.com"
    judge0_timeout_seconds: int = 30

    # === Paystack ===
    paystack_secret_key: str = ""
    paystack_public_key: str = ""
    paystack_webhook_secret: str = ""

    # === SMTP ===
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "noreply@devbridge.app"
    smtp_use_tls: bool = True

    # === FCM ===
    fcm_project_id: str = ""
    fcm_service_account_json: str = ""

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_cors_origins(cls, v):
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()