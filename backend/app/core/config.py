"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_ENV = str(Path(__file__).resolve().parents[2] / ".env")


class Settings(BaseSettings):
    """Typed runtime configuration for CareerPilot AI."""

    model_config = SettingsConfigDict(
        env_file=(".env", _BACKEND_ENV),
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
    export_storage_dir: str = "./data/exports"
    embedding_cache_dir: str = "./data/models"
    embedding_model_name: str = "all-MiniLM-L6-v2"
    enable_local_embeddings: bool = True
    max_resume_upload_bytes: int = 5 * 1024 * 1024

    # AI Gateway (Gemini default using active Dec 2026 Free-Tier-compatible models)
    ai_provider: Literal["gemini", "openai", "local"] = "gemini"
    gemini_api_key: str = ""
    gemini_model_fast: str = "gemini-3.5-flash-lite"
    gemini_model_reasoning: str = "gemini-3.8-flash"

    # Future OpenAI / Ollama OpenAI-compatible settings
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model_fast: str = "gpt-4o-mini"
    openai_model_reasoning: str = "gpt-4o"
    local_llm_base_url: str = "http://localhost:11434/v1"
    local_llm_model: str = "llama3.1:8b"

    ai_timeout_seconds: float = 30.0
    ai_max_retries: int = 2
    ai_rate_limit_per_minute: int = 20

    # GitHub Public REST Intelligence (backend-only optional PAT for higher rate limits)
    github_api_base_url: str = "https://api.github.com"
    github_api_token: str = ""
    github_max_repos: int = 12
    github_max_files_per_repo: int = 8
    github_max_file_bytes: int = 40_000
    github_max_total_bytes_per_repo: int = 120_000

    # Isolated Code Execution & SQL Practice (Phase 5)
    # Disabled by default until a cgroup-v1 Linux/microVM Judge0 worker is connected.
    code_execution_enabled: bool = False
    judge0_base_url: str = ""
    judge0_api_key: str = ""
    execution_max_concurrent: int = 2
    execution_queue_max_pending: int = 8
    execution_rate_limit_per_minute: int = 20
    execution_max_source_bytes: int = 65_536
    execution_max_stdin_bytes: int = 32_768
    execution_max_stdout_bytes: int = 65_536
    execution_cpu_time_limit_seconds: float = 2.0
    execution_wall_time_limit_seconds: float = 5.0
    execution_memory_limit_kb: int = 262_144
    execution_max_processes: int = 16
    sql_practice_timeout_ms: int = 1_000
    sql_practice_max_rows: int = 200

    # AI Interview Prep & Modular Voice Runtime (Phase 6)
    # Gemini Live bidiGenerateContent and local Whisper engines stay disabled by default.
    voice_stt_provider: Literal["browser_web_speech", "faster_whisper_disabled"] = (
        "browser_web_speech"
    )
    voice_tts_provider: Literal["browser_speech_synthesis", "disabled"] = (
        "browser_speech_synthesis"
    )
    gemini_live_enabled: bool = False
    interview_max_duration_minutes: int = 90
    interview_max_concurrent_sessions: int = 3
    interview_max_audio_upload_bytes: int = 10 * 1024 * 1024
    interview_audio_retention_days: int = 30

    @computed_field  # type: ignore[prop-decorator]
    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
