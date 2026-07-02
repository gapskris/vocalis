from loguru import logger

# Re-export from Core
from core.config import settings
from core.models import ollama_embed, get_sparse_model, get_reranker
from core.splitters import get_text_splitter, get_semantic_text_splitter
from core.vector_store import (
    get_qdrant_client, 
    ensure_collection, 
    add_hybrid_documents,
    delete_points_by_datasource
)
from core.loaders import text_segments_from_file, _load_excel_as_markdown
from core.ingestion import ingest, index_html_page, refresh_job
from core.search import retrieve

# For backward compatibility with scripts that import from indexer
DEFAULT_CHUNK_SIZE = settings.RAG_CHUNK_SIZE
DEFAULT_CHUNK_OVERLAP = settings.RAG_CHUNK_OVERLAP

def load_config(assistant_id: str = None) -> dict:
    """Legacy helper for backward compatibility."""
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

__all__ = [
    "load_config", "DEFAULT_CHUNK_SIZE", "DEFAULT_CHUNK_OVERLAP",
    "ollama_embed", "get_sparse_model", "get_reranker",
    "get_text_splitter", "get_semantic_text_splitter",
    "get_qdrant_client", "ensure_collection", "add_hybrid_documents", "delete_points_by_datasource",
    "text_segments_from_file", "_load_excel_as_markdown",
    "ingest", "index_html_page", "refresh_job",
    "retrieve"
]

logger.info("[indexer] Loaded via Facade (Refactored Architecture)")
