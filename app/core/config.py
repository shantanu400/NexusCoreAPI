"""
Configuration Management
========================

WHY:
- All settings in one place
- Type-safe (Pydantic validates)
- Reads from .env file or environment variables
- Different values for dev/staging/production

INDUSTRY PRACTICE:
- Never hardcode secrets in code
- Use .env locally
- Use secret managers in production (AWS Secrets, Vault, etc.)

ANALOGY:
Think of this as the "company policy document."
Every department (module) refers to it for rules and credentials.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # ── Application ──────────────────────────
    # Service: NexusCoreAPI - AI-powered backend with LLM integration
    app_name: str = "NexusCoreAPI"
    app_env: str = "development"
    debug: bool = False
    secret_key: str = "change-me"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    # ── Database ─────────────────────────────
    # SECURITY: Must be provided via .env or environment variables
    # For local dev: postgresql+asyncpg://postgres:postgres@db:5432/myapp
    # For prod: Must use secret manager (AWS Secrets, Vault, etc.)
    database_url: str = "postgresql+asyncpg://postgres:postgres@db:5432/myapp"
    database_url_sync: str = "postgresql://postgres:postgres@db:5432/myapp"

    # ── Redis ────────────────────────────────
    # SECURITY: Can be overridden via .env
    # Local dev: redis://redis:6379/0
    # Prod: redis://prod-redis-host:6379/0 (from secret manager)
    redis_url: str = "redis://redis:6379/0"

    # ── Kafka ────────────────────────────────
    # SECURITY: Hostnames and topics can stay in code (not secrets)
    # If Kafka requires auth, those credentials should be in .env
    kafka_bootstrap_servers: str = "kafka:9092"
    kafka_topic_user_events: str = "user-events"
    kafka_topic_ai_events: str = "ai-events"

    # ── Celery ───────────────────────────────
    # SECURITY: Broker URLs must be overridden in production
    # Uses Redis, so credentials come from redis_url above
    celery_broker_url: str = "redis://redis:6379/1"
    celery_result_backend: str = "redis://redis:6379/2"

    # ── AI / LLM ─────────────────────────────
    # SECURITY: API keys MUST be empty by default and provided via .env/.secrets
    openai_api_key: str = ""
    llm_model: str = "gpt-3.5-turbo"
    embedding_model: str = "text-embedding-ada-002"

    # LLM provider: "openai" or "gemini"
    llm_provider: str = "openai"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-flash-latest"

    # ── Email ────────────────────────────────
    # SECURITY: SMTP credentials MUST be provided via .env or secret manager
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """
    Returns cached Settings instance.

    lru_cache ensures this runs only ONCE.
    Every call after first returns same object.

    WHY cache?
    - Reading .env file every request is wasteful
    - Settings don't change during runtime
    - This is a simple singleton pattern
    """
    return Settings()