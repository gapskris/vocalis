import time
import hashlib
from typing import Dict, Any, Optional
from loguru import logger

# Simple In-Memory Cache with TTL
_RAG_CACHE: Dict[str, Dict[str, Any]] = {}

def get_cache_key(assistant: str, query: str, config: dict, tenant_id: Optional[int] = None) -> str:
    """
    Generate a stable cache key. 
    If assistant is 'global' or tenant_id is None, it's a global cache entry.
    """
    tenant_part = str(tenant_id) if tenant_id and assistant != "global" else "global"
    payload = f"{tenant_part}:{assistant}:{query}:{config.get('top_k', 3)}"
    return hashlib.sha256(payload.encode()).hexdigest()

def get_cached_result(cache_key: str, ttl: int = 600) -> Optional[Any]:
    """Retrieve a result from cache if it's still valid (TTL-based)."""
    now = time.time()
    if cache_key in _RAG_CACHE:
        entry = _RAG_CACHE[cache_key]
        if (now - entry["timestamp"]) < ttl:
            return entry["data"]
        else:
            # Entry expired
            del _RAG_CACHE[cache_key]
    return None

def set_cached_result(cache_key: str, data: Any):
    """Store a result in the cache with the current timestamp."""
    _RAG_CACHE[cache_key] = {
        "timestamp": time.time(),
        "data": data
    }

def invalidate_cache(assistant: Optional[str] = None):
    """Clear specific assistant cache or everything."""
    if assistant:
        keys_to_del = [k for k in _RAG_CACHE if f":{assistant}:" in k]
        for k in keys_to_del:
            if k in _RAG_CACHE: del _RAG_CACHE[k]
        logger.info(f"[cache] Invalidated {len(keys_to_del)} entries for assistant: {assistant}")
    else:
        _RAG_CACHE.clear()
        logger.info("[cache] Global cache cleared.")

# --- Embedding Cache (NFR-COST-005) ---
class InMemoryEmbeddingCache:
    """Simple in-memory cache for embeddings to reduce Ollama/OpenAI load."""
    def __init__(self):
        self._cache: Dict[str, Any] = {}

    def get(self, key: str) -> Optional[Any]:
        return self._cache.get(key)

    def set(self, key: str, value: Any):
        self._cache[key] = value

embedding_cache = InMemoryEmbeddingCache()

def clear_cache():
    """Clear all entries from the cache."""
    _RAG_CACHE.clear()
    embedding_cache._cache.clear()
