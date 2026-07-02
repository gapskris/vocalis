import os
from loguru import logger
from core.config import settings

# --- Ollama Embeddings (Dense) ---
# Created immediately as it's the core dependency
from .cache import embedding_cache

class CachedEmbeddings:
    def __init__(self, inner, provider_name="Ollama"):
        self.inner = inner
        self.provider_name = provider_name

    def embed_documents(self, texts):
        results = [None] * len(texts)
        missing_indices = []
        missing_texts = []
        for i, t in enumerate(texts):
            # Strip the 'search_document: ' prefix for caching if present
            clean_text = t
            if t.startswith("search_document: "):
                clean_text = t[len("search_document: "):]
            
            cached = embedding_cache.get(clean_text)
            if cached:
                results[i] = cached
            else:
                missing_indices.append(i)
                missing_texts.append(t)
        
        if missing_texts:
            logger.debug(f"[CachedEmbeddings] Fetching {len(missing_texts)} missing embeddings from {self.provider_name} in batches...")
            batch_size = getattr(settings, 'EMBEDDING_BATCH_SIZE', 32)
            new_embeddings = []
            for batch_start in range(0, len(missing_texts), batch_size):
                batch = missing_texts[batch_start:batch_start + batch_size]
                logger.debug(f"[CachedEmbeddings] Embedding batch {batch_start // batch_size + 1} ({len(batch)} docs)...")
                batch_vecs = self.inner.embed_documents(batch)
                new_embeddings.extend(batch_vecs)
            for idx, vector in zip(missing_indices, new_embeddings):
                results[idx] = vector
                # Again, save without the prefix for multi-purpose use
                clean_text = texts[idx]
                if clean_text.startswith("search_document: "):
                    clean_text = clean_text[len("search_document: "):]
                embedding_cache.set(clean_text, vector)
        return results

    def embed_query(self, text):
        cached = embedding_cache.get(text)
        if cached:
            return cached
        logger.debug(f"[CachedEmbeddings] Fetching missing query embedding from {self.provider_name}...")
        vector = self.inner.embed_query(text)
        embedding_cache.set(text, vector)
        return vector

# Smart Embedding Picker (Strict: Respect Config Gate)
provider = settings.get_embedding_provider()
logger.info(f"[models] Initializing embedding provider: {provider}")

if provider == "openai":
    from langchain_openai import OpenAIEmbeddings
    model_name = settings.OPENAI_EMBEDDING_MODEL
    logger.info(f"[models] Initializing OpenAI Embeddings using {model_name}")
    _raw_embed = OpenAIEmbeddings(
        model=model_name,
        api_key=settings.OPENAI_API_KEY,
        dimensions=settings.RAG_DENSE_DIMENSION
    )
elif provider == "fastembed":
    from langchain_community.embeddings.fastembed import FastEmbedEmbeddings
    model_name = settings.FASTEMBED_EMBEDDING_MODEL
    logger.info(f"[models] Initializing FastEmbed Embeddings using {model_name}")
    _raw_embed = FastEmbedEmbeddings(
        model_name=model_name,
        cache_dir="./.fastembed_cache",
        threads=settings.FASTEMBED_THREADS
    )

else:
    # Default to Ollama
    model_name = settings.OLLAMA_EMBEDDING_MODEL
    ollama_url = settings.OLLAMA_URL
    
    logger.info(f"[models] Initializing Ollama Embeddings using {model_name} at {ollama_url}")
    from langchain_ollama import OllamaEmbeddings
    _raw_embed = OllamaEmbeddings(
        model=model_name, 
        base_url=ollama_url
    )

# Wrapped Singleton (NFR-COST-005)
dense_embed = CachedEmbeddings(_raw_embed, provider_name=provider.capitalize())
# Alias for backwards compatibility with main.py / indexer.py / search.py
ollama_embed = dense_embed

# Global Singletons for Lazy Loading
_SPARSE_MODEL = None
_RERANKER = None

# --- Model Registry & Context Limits ---
# Known token limits for popular embedding models.
# 1 token approx 4 characters for English text.
MODEL_LIMITS = {
    "nomic-embed-text": 2048,
    "nomic-ai/nomic-embed-text-v1.5": 2048,
    "nomic-ai/nomic-embed-text-v1.5-Q": 2048,
    "nomic-ai/nomic-embed-text-v1": 2048,
    "mxbai-embed-large": 512,
    "mixedbread-ai/mxbai-embed-large-v1": 512,
    "all-minilm": 256,
    "sentence-transformers/all-MiniLM-L6-v2": 256,
    "bge-m3": 8192,
    "BAAI/bge-m3": 8192,
    "snowflake-arctic-embed": 512,
    "text-embedding-3-small": 8192,
}

def get_embedding_context_length() -> int:
    """
    Get the safe character limit for the current embedding model.
    Returns: Approx character count (tokens * 3) minus buffer.
    """
    provider = settings.get_embedding_provider()
    if provider == "openai":
        model_name = settings.OPENAI_EMBEDDING_MODEL
    else:
        model_name = settings.OLLAMA_EMBEDDING_MODEL
    # Clean model name (remove tags like :latest)
    base_name = model_name.split(":")[0]
    
    # Get token limit, default to safe 2048 if unknown
    token_limit = MODEL_LIMITS.get(base_name, 2048)
    
    # Convert to characters (safer estimate: 3 chars per token + buffer)
    # Using 4.0 was too optimistic for some content
    char_limit = (token_limit * 3) - 100
    
    logger.info(f"[models] Model '{model_name}' detected. Context window: {token_limit} tokens (~{char_limit} chars).")
    return char_limit

def get_sparse_model():
    """Lazy load FastEmbed sparse model (Qdrant/bm25)."""
    global _SPARSE_MODEL
    if _SPARSE_MODEL is None:
        logger.info("[models] Initializing FastEmbed sparse model...")
        try:
            from fastembed import SparseTextEmbedding
            _SPARSE_MODEL = SparseTextEmbedding(model_name="Qdrant/bm25", cache_dir="./.fastembed_cache")

        except ImportError:
            logger.error("fastembed not installed. Sparse vectors will fail.")
            raise
    return _SPARSE_MODEL

def get_reranker():
    """Lazy load FlashRank reranker (ms-marco-MiniLM-L-12-v2)."""
    global _RERANKER
    if _RERANKER is None:
        logger.info("[models] Initializing FlashRank reranker...")
        try:
            from flashrank import Ranker
            _RERANKER = Ranker(model_name="ms-marco-MiniLM-L-12-v2")
        except ImportError:
            logger.error("flashrank not installed. Reranking will fail.")
            raise
    return _RERANKER
