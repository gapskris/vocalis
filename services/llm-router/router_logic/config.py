import os
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional, List

class LlmRouterSettings(BaseSettings):
    """
    Centralized configuration for the LLM Router service.
    Follows the zero-gap enterprise architecture.
    """
    model_config = SettingsConfigDict(
        # NFR-ARCH-001: Support unified .env lookup from project root
        env_file=(".env",) if os.getenv("ENV") == "production" else (
            ".env", 
            os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.env"))
        ),
        env_file_encoding='utf-8',
        extra='ignore',
        env_ignore_empty=True
    )

    # Zero Gap Fidelity: Global API Hardening Suite
    STRIPE_SECRET_KEY: str = os.getenv("STRIPE_SECRET_KEY", "sk_test_mock")
    HUBSPOT_API_KEY: str = os.getenv("HUBSPOT_API_KEY", "hs_test_mock")
    TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY", "tv_test_mock")
    JIRA_API_KEY: str = os.getenv("JIRA_API_KEY", "jira_test_mock")
    AWS_ACCESS_KEY: str = os.getenv("AWS_ACCESS_KEY", "aws_test_mock")
    SLACK_WEBHOOK_URL: str = os.getenv("SLACK_WEBHOOK_URL", "slack_test_mock")
    GOOGLE_CALENDAR_KEY: str = os.getenv("GOOGLE_CALENDAR_KEY", "google_test_mock")
    
    # SMTP Configuration for real outbound emails
    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    
    # Core Environment
    ENVIRONMENT: str = "development"
    LLM_ROUTER_API_KEY: str = Field(..., description="API Key for internal service auth")
    
    # LLM Provider Configuration
    SYSTEM_DEFAULT_PROVIDER: str = "groq"
    
    # Embedding Configuration
    # Defaults are environment-gated: Prod -> fastembed, Local -> ollama
    EMBEDDING_PROVIDER: Optional[str] = None
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"
    OLLAMA_URL: str = "http://127.0.0.1:11434"
    OLLAMA_CLOUD_URL: Optional[str] = "https://ollama.com"
    FASTEMBED_EMBEDDING_MODEL: str = "nomic-ai/nomic-embed-text-v1.5"
    
    # External LLM Keys
    MISTRAL_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    GROQ_API_KEY: Optional[str] = None
    
    # Models
    MISTRAL_MODEL: str = "mistral-large-latest"
    OPENAI_MODEL: str = "gpt-4o-mini"
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    OLLAMA_MODEL: str = "llama3.2"
    TRANSLATION_MODEL: str = "llama-3.1-8b-instant"
    SENTIMENT_MODEL: str = "llama-3.3-70b-versatile"
    DETECTION_MODEL: str = "llama-3.1-8b-instant"

    # Memory & Cache
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    SEMANTIC_CACHE_THRESHOLD: float = 0.98
    LLM_ROUTER_MEMORY_DIR: str = "chat_sessions"

    # Monitoring & Metrics
    SENTRY_DSN: Optional[str] = None
    ENABLE_OTEL: bool = False
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://localhost:4318/v1/traces"
    PROM_PORT: int = 8010
    VOCALIS_GUARDRAIL_STRATEGY: str = "strict"
    FORCE_API_KEY: bool = False

    # External Service URLs (NFR-ARCH-001)
    RAG_SERVICE_URL: str = "http://127.0.0.1:8106"
    RAG_API_KEY: str = ""

    def get_embedding_provider(self) -> str:
        """Logic-rich picker for embedding provider."""
        if self.EMBEDDING_PROVIDER:
            return self.EMBEDDING_PROVIDER.lower()
        
        # Gating fallback if not explicitly set
        if self.ENVIRONMENT.lower() in ["prod", "production"]:
            return "fastembed"
        return "ollama"

# Instantiate settings
settings = LlmRouterSettings()
