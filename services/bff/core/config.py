from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional
import os

class BffSettings(BaseSettings):
    """
    Centralized configuration for the BFF service.
    Validates environment variables on startup.
    """
    model_config = SettingsConfigDict(
        env_file=(".env",) if os.getenv("ENV") == "production" else (
            ".env", 
            os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.env"))
        ),
        env_file_encoding='utf-8',
        extra='ignore',
        env_nested_delimiter='__',
        # NFR-ARCH-001: Allow missing file so Docker env vars take precedence
        env_ignore_empty=True
    )

    # Server Configuration
    ENVIRONMENT: str = "development"
    PORT: int = 8003
    SECRET_KEY: str = Field(
        "dev_secret_key_for_local_testing_only_change_in_production", 
        description="JWT Signing Key"
    )
    DATABASE_URL: str = Field(
        "postgresql://vocalis:vocalis@postgres:5432/vocalis",
        description="PostgreSQL DSN"
    )
    
    # Database Pooling
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 30
    DB_POOL_RECYCLE: int = 1800
    DB_POOL_TIMEOUT: int = 30

    # Downstream Services
    LLM_ROUTER_URL: str = "http://127.0.0.1:8005"
    LLM_ROUTER_API_KEY: str = "k12nA6X6ecxwC-qNgH2M6Se2nhZ4_sCIbvnsOT-WDss"
    RAG_SERVICE_URL: str = "http://127.0.0.1:8006"
    RAG_API_KEY: str = "bR3MT6VNCQQgi7cz-i4hxhLEccvvVZf97dIMHAkTvOc"
    VOICE_STT_URL: str = "http://127.0.0.1:8007"
    VOICE_TTS_URL: str = "http://127.0.0.1:8008"
    QDRANT_URL: str = "http://127.0.0.1:6333"
    OPENAI_API_KEY: Optional[str] = None

    # Timeouts
    RAG_SERVICE_TIMEOUT: float = 30.0
    LLM_ROUTER_TIMEOUT: float = 120.0

    # LLM Defaults
    SYSTEM_DEFAULT_PROVIDER: str = "groq"
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    MISTRAL_MODEL: str = "mistral-large-latest"
    OPENAI_MODEL: str = "gpt-4o-mini"
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"
    OLLAMA_MODEL: str = ""

    # Security & Encryption
    ENCRYPTION_KEY: str = Field(
        "vX_4N_TzJ9J8zJzW-pWzZzW-pWzZzW-pWzZzW-pWzA=", 
        description="Fernet key for sensitive data"
    )
    
    # Monitoring & Logging
    LOG_LEVEL: str = "INFO"
    SENTRY_DSN: Optional[str] = None
    ENABLE_OTEL: bool = False
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://127.0.0.1:4318/v1/traces"
    PROM_PORT: int = 8009
    AUDIT_LOG_VERBOSITY: str = "LOW"
    AUDIT_LOG_RETENTION_DAYS: int = 30

    # Caching & Guardrails
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    SEMANTIC_CACHE_THRESHOLD: float = 0.98
    VOCALIS_GUARDRAIL_STRATEGY: str = "hybrid"

    # Analytics
    POSTHOG_KEY: str = "demo"
    POSTHOG_HOST: str = "https://app.posthog.com"

    # Testing
    TEST_MODE: bool = False
    API_URL: str = "http://localhost:8003"

# Instantiate settings singleton
# This will raise a ValidationError if required fields are missing
settings = BffSettings()
