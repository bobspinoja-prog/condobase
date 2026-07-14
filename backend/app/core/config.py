from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()


def _int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return int(value)


def _bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value.casefold() in {"1", "true", "yes", "on"}


class Settings(BaseModel):
    app_name: str = "CondoBase API"
    api_version: str = "1.0.0-pilot"
    environment: str = os.getenv("ENVIRONMENT", "development")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://condobase:condobase@localhost:5432/condobase",
    )
    secret_key: str = os.getenv("SECRET_KEY", "change-this-development-secret-key-please")
    access_token_expire_minutes: int = _int_env("ACCESS_TOKEN_EXPIRE_MINUTES", 60)
    refresh_token_expire_minutes: int = _int_env("REFRESH_TOKEN_EXPIRE_MINUTES", 60 * 24 * 7)
    auto_create_tables: bool = _bool_env("AUTO_CREATE_TABLES", True)
    enable_dev_default_admin: bool = _bool_env(
        "ENABLE_DEV_DEFAULT_ADMIN",
        os.getenv("ENVIRONMENT", "development").casefold() == "development",
    )
    seed_demo_data: bool = _bool_env("SEED_DEMO_DATA", True)
    default_organization_name: str = os.getenv("DEFAULT_ORGANIZATION_NAME", "Organizacao principal")
    default_admin_email: str = os.getenv(
        "DEFAULT_ADMIN_EMAIL",
        "admin@condobase.demo",
    )
    default_admin_password: str = os.getenv("DEFAULT_ADMIN_PASSWORD", "abc@123")
    backup_dir: str = os.getenv("BACKUP_DIR", "backups")
    backup_retention_days: int = _int_env("BACKUP_RETENTION_DAYS", 30)
    auto_backup_enabled: bool = _bool_env("AUTO_BACKUP_ENABLED", False)
    auto_backup_interval_hours: int = _int_env("AUTO_BACKUP_INTERVAL_HOURS", 24)
    max_import_bytes: int = _int_env("MAX_IMPORT_BYTES", 10 * 1024 * 1024)
    cors_origins: str = os.getenv("CORS_ORIGINS", "*")
    allowed_hosts: str = os.getenv("ALLOWED_HOSTS", "*")
    security_headers_enabled: bool = _bool_env("SECURITY_HEADERS_ENABLED", True)
    rate_limit_enabled: bool = _bool_env("RATE_LIMIT_ENABLED", True)
    rate_limit_requests: int = _int_env("RATE_LIMIT_REQUESTS", 240)
    rate_limit_window_seconds: int = _int_env("RATE_LIMIT_WINDOW_SECONDS", 60)
    login_rate_limit_requests: int = _int_env("LOGIN_RATE_LIMIT_REQUESTS", 10)
    login_rate_limit_window_seconds: int = _int_env("LOGIN_RATE_LIMIT_WINDOW_SECONDS", 60)
    inspection_media_dir: str = os.getenv("INSPECTION_MEDIA_DIR", "inspection_media")
    max_inspection_photo_bytes: int = _int_env("MAX_INSPECTION_PHOTO_BYTES", 8 * 1024 * 1024)
    ai_suggestions_enabled: bool = _bool_env("AI_SUGGESTIONS_ENABLED", False)
    anthropic_api_key: str | None = os.getenv("ANTHROPIC_API_KEY") or None
    ai_suggestion_model: str = os.getenv("AI_SUGGESTION_MODEL", "claude-opus-4-8")

    @property
    def is_production(self) -> bool:
        return self.environment.casefold() == "production"

    def validate_production_ready(self) -> None:
        if not self.is_production:
            return
        if self.enable_dev_default_admin:
            raise RuntimeError("ENABLE_DEV_DEFAULT_ADMIN deve ficar desativado em producao.")
        normalized_secret = self.secret_key.casefold()
        if (
            self.secret_key == "change-this-development-secret-key-please"
            or "troque" in normalized_secret
            or "change-this" in normalized_secret
            or len(self.secret_key) < 32
        ):
            raise RuntimeError("SECRET_KEY deve ser forte em producao.")
        if "*" in {origin.strip() for origin in self.cors_origins.split(",")}:
            raise RuntimeError("CORS_ORIGINS nao pode usar '*' em producao.")
        if "*" in {host.strip() for host in self.allowed_hosts.split(",")}:
            raise RuntimeError("ALLOWED_HOSTS nao pode usar '*' em producao.")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
