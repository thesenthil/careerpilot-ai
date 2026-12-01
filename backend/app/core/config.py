"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime configuration for CareerPilot AI."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "CareerPilot AI"
    app_env: Literal["development", "test", "production"] = "development"
    debug: bool = True
    log_level: str = "INFO"

    database_url: str = (
        "postgresql+asyncpg://careerpilot:careerpilot_dev_password@localhost:5432/careerpilot"
    )
    redis_url: str = "redis://localhost:6379/0"

    secret_key: str = Field(
        default="dev-only-change-this-secret-key-to-32-plus-bytes",
        min_length=16,
    )
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    cookie_secure: bool = False

    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    upload_storage_dir: str = "./data/uploads"
    max_resume_upload_bytes: int = 5 * 1024 * 1024

    ai_provider: Literal["gemini", "openai", "anthropic", "local"] = "gemini"
    gemini_api_key: str = ""
    gemini_model_fast: str = "gemini-2.5-flash"
    gemini_model_reasoning: str = "gemini-2.5-pro"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
