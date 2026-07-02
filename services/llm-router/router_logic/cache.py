import os
import json
import time
import hashlib
from typing import Optional, Dict
from loguru import logger
import redis
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance, PointStruct, Filter, FieldCondition, MatchValue

# Phase 24: Cache TTL (default 24 hours)
CACHE_TTL_SECONDS = int(os.getenv("SEMANTIC_CACHE_TTL", 86400))
SEMANTIC_THRESHOLD = float(os.getenv("SEMANTIC_CACHE_THRESHOLD", 0.98))

class SemanticCache:
    """
    Hybrid Semantic Cache:
    - Redis: O(1) Exact Match & Payload Storage (with TTL)
    - Qdrant: Semantic Similarity Search (>98% match)
    
    NFR-CACHE-004: Redis-backed scalable caching
    """
    def __init__(self, collection_name: str = "semantic_cache"):
        self.qdrant_host = os.getenv("QDRANT_HOST", "127.0.0.1")
        self.qdrant_port = int(os.getenv("QDRANT_PORT", 6333))
        self.redis_host = os.getenv("REDIS_HOST", "127.0.0.1")
        self.redis_port = int(os.getenv("REDIS_PORT", 6379))
        self.collection_name = collection_name
        
        self._qdrant_client = None
        self._redis_client = None

    @property
    def qdrant(self):
        if self._qdrant_client is None:
            self._qdrant_client = QdrantClient(host=self.qdrant_host, port=self.qdrant_port)
            self._ensure_collection()
        return self._qdrant_client

    @property
    def redis(self):
        if self._redis_client is None:
            try:
                self._redis_client = redis.Redis(
                    host=self.redis_host, 
                    port=self.redis_port, 
                    decode_responses=True,
                    socket_connect_timeout=2
                )
                self._redis_client.ping()
            except Exception as e:
                logger.error(f"[cache] Redis connection failed: {e}")
                return None
        return self._redis_client

    def _ensure_collection(self):
        try:
            if not self._qdrant_client.collection_exists(self.collection_name):
                logger.info(f"[cache] Creating semantic cache collection '{self.collection_name}'...")
                self._qdrant_client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(size=768, distance=Distance.COSINE)
                )
        except Exception as e:
            logger.error("[cache] Error ensuring collection: {}", e)

    def _get_cache_key(self, text: str, context: Optional[str] = None, tenant_id: Optional[str] = None) -> str:
        """
        Standardized cache key for Redis & Qdrant IDs.
        Format: vocalis:cache:{tenant_id}:{hash}
        """
        payload = text.strip().lower()
        if context:
            ctx_hash = hashlib.sha256(context.encode('utf-8')).hexdigest()
            payload = f"{payload}:{ctx_hash}"
        
        content_hash = hashlib.md5(payload.encode('utf-8')).hexdigest()
        tenant = tenant_id if tenant_id else "global"
        return f"vocalis:cache:{tenant}:{content_hash}"

    def get(self, prompt: str, embed_fn, context: Optional[str] = None, tenant_id: Optional[str] = None) -> Optional[Dict]:
        """
        Retrieve a cached response.
        1. Redis Exact Match (fastest)
        2. Qdrant Similarity Search (semantic hit)
        """
        cache_key = self._get_cache_key(prompt, context, tenant_id)
        
        # 1. Try Redis Exact Match
        r = self.redis
        if r:
            try:
                cached_data = r.get(cache_key)
                if cached_data:
                    logger.info(f"[cache] Redis exact match hit: {cache_key}")
                    return json.loads(cached_data)
            except Exception as e:
                logger.warning(f"[cache] Redis get failed: {e}")

        # 2. Try Qdrant Similarity Match (ONLY if no context, to avoid context mismatch)
        if not context:
            try:
                query_vector = embed_fn(prompt)
                if hasattr(query_vector, "tolist"):
                    query_vector = query_vector.tolist()
                
                search_result = self.qdrant.query_points(
                    collection_name=self.collection_name,
                    query=query_vector,
                    query_filter=Filter(
                        must=[FieldCondition(key="tenant_id", match=MatchValue(value=str(tenant_id)))]
                    ) if tenant_id else None,
                    limit=1,
                    score_threshold=SEMANTIC_THRESHOLD
                ).points
                
                if search_result:
                    entry = search_result[0].payload
                    logger.info(f"[cache] Qdrant similarity hit (score: {search_result[0].score:.4f}, tenant: {tenant_id})")
                    # If we have a semantic hit, populate Redis for future exact hits
                    if r:
                        r.setex(cache_key, CACHE_TTL_SECONDS, json.dumps(entry))
                    return entry
            except Exception as e:
                logger.warning(f"[cache] Qdrant search failed: {e}")
            
        return None

    def set(self, prompt: str, answer: str, provider: str, embed_fn, context: Optional[str] = None, tenant_id: Optional[str] = None):
        """
        Store a response in both Redis and Qdrant.
        """
        cache_key = self._get_cache_key(prompt, context, tenant_id)
        payload = {
            "answer": answer,
            "provider": provider,
            "timestamp": time.time(),
            "prompt": prompt,
            "context_aware": bool(context),
            "tenant_id": str(tenant_id) if tenant_id else None,
        }

        # 1. Store in Redis (Exact Match + Persistence)
        r = self.redis
        if r:
            try:
                r.setex(cache_key, CACHE_TTL_SECONDS, json.dumps(payload))
            except Exception as e:
                logger.error(f"[cache] Redis set failed: {e}")

        # 2. Store in Qdrant (Semantic Similarity)
        try:
            vector = embed_fn(prompt)
            if hasattr(vector, "tolist"):
                vector = vector.tolist()
                
            self.qdrant.upsert(
                collection_name=self.collection_name,
                points=[
                    PointStruct(
                        id=hashlib.md5(cache_key.encode()).hexdigest(), # Qdrant needs UUID or hex-string
                        vector=vector,
                        payload=payload
                    )
                ]
            )
            logger.info(f"[cache] Stored entry in Qdrant+Redis: {cache_key}")
        except Exception as e:
            logger.error(f"[cache] Qdrant upsert failed: {e}")

# Global singleton
cache = SemanticCache()
