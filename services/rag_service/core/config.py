import os
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class RagSettings(BaseSettings):
    """
    Centralized configuration for the RAG service.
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

    # Core Environment
    ENVIRONMENT: str = "development"
    RAG_API_KEY: str = Field(..., description="API Key for internal service auth")
    BFF_SERVICE_URL: str = "http://localhost:8003"
    
    # Qdrant Configuration
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_COLLECTION: str = "nomic_hybrid"
    
    # Embedding Configuration
    # Defaults are environment-gated: Prod -> fastembed, Local -> ollama (or fastembed if enterprise)
    EMBEDDING_PROVIDER: Optional[str] = None
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"
    OLLAMA_URL: str = "http://127.0.0.1:11434"
    FASTEMBED_EMBEDDING_MODEL: str = "nomic-ai/nomic-embed-text-v1.5"
    FASTEMBED_THREADS: int = 4        # Limit ONNX threads to prevent OOM on large batches
    EMBEDDING_BATCH_SIZE: int = 32    # Max segments per embedding call
    RAG_DENSE_DIMENSION: int = 768

    # Search Logic
    RAG_MIN_SCORE: float = 0.70
    RAG_FALLBACK_SCORE: float = 0.5
    RAG_DENSE_WEIGHT: float = 1.0
    RAG_BM25_WEIGHT: float = 0.3
    RAG_TOP_K: int = 3
    RAG_CHUNK_SIZE: int = 1000
    RAG_CHUNK_OVERLAP: int = 100
    RAG_USE_SEMANTIC: bool = False
    RAG_ELITE_THRESHOLD: float = 0.85 # Combined score for "Gold" chunks

    # External LLM Keys (for embeddings if needed)
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    # Monitoring & Metrics
    SENTRY_DSN: Optional[str] = None
    ENABLE_OTEL: bool = False
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://localhost:4318/v1/traces"
    PROM_PORT: int = 8011

    def get_embedding_provider(self) -> str:
        """Logic-rich picker for embedding provider."""
        if self.EMBEDDING_PROVIDER:
            return self.EMBEDDING_PROVIDER.lower()
        
        # Gating fallback if not explicitly set
        if self.ENVIRONMENT.lower() in ["prod", "production"]:
            return "fastembed"
        return "ollama"

# Instantiate settings
settings = RagSettings()

# --- Legacy Aliases for Backward Compatibility ---
# These allow existing code to import constants directly from core.config
MIN_SCORE = settings.RAG_MIN_SCORE
FALLBACK_SCORE = settings.RAG_FALLBACK_SCORE
DENSE_WEIGHT = settings.RAG_DENSE_WEIGHT
BM25_WEIGHT = settings.RAG_BM25_WEIGHT
DEFAULT_TOP_K = settings.RAG_TOP_K
DEFAULT_CHUNK_SIZE = settings.RAG_CHUNK_SIZE
DEFAULT_CHUNK_OVERLAP = settings.RAG_CHUNK_OVERLAP
DEFAULT_USE_SEMANTIC = settings.RAG_USE_SEMANTIC
DEFAULT_DENSE_DIMENSION = settings.RAG_DENSE_DIMENSION
BFF_INTERNAL_URL = settings.BFF_SERVICE_URL
RAG_API_KEY = settings.RAG_API_KEY

def load_config(assistant_id: str = None) -> dict:
    """Legacy helper for backward compatibility with external scripts."""
    return {
        "top_k": settings.RAG_TOP_K,
        "chunk_size": settings.RAG_CHUNK_SIZE,
        "chunk_overlap": settings.RAG_CHUNK_OVERLAP,
        "use_semantic": settings.RAG_USE_SEMANTIC,
        "qdrant": {
            "host": settings.QDRANT_URL.split("//")[-1].split(":")[0],
            "port": int(settings.QDRANT_URL.split(":")[-1]) if ":" in settings.QDRANT_URL.split("//")[-1] else 6333
        }
    }
