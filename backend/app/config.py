"""Environment-based configuration for InsightPulse AI."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "development"
    APP_NAME: str = "InsightPulse AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    BACKEND_PORT: int = 8095
    FRONTEND_PORT: int = 5173

    POSTGRES_USER: str = "insightpulse"
    POSTGRES_PASSWORD: str = "insightpulse_dev_pwd"
    POSTGRES_DB: str = "insightpulse_db"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5495
    DATABASE_URL: str = (
        "postgresql+psycopg://insightpulse:insightpulse_dev_pwd@localhost:5495/insightpulse_db"
    )

    SYNTHETIC_SEED: int = 42
    SYNTHETIC_REVIEW_COUNT: int = 10250

    # AI Provider settings ("demo" or "openai")
    AI_PROVIDER_MODE: str = "demo"
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIMENSION: int = 64

    # Cost, retry, and security guardrails
    LLM_TIMEOUT_SECONDS: int = 30
    LLM_MAX_RETRIES: int = 3
    LLM_MAX_TOKENS_PER_REQUEST: int = 1200
    DAILY_TOKEN_BUDGET: int = 500000
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 180
    MAX_UPLOAD_SIZE_MB: int = 50

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://localhost:4173"
    API_AUTH_TOKEN: str = "demo-enterprise-api-key"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_live_llm_configured(self) -> bool:
        return self.AI_PROVIDER_MODE.lower() == "openai" and bool(self.OPENAI_API_KEY.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
