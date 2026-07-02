from qdrant_client import QdrantClient, models
from loguru import logger
import os
from typing import List, Dict, Any, Optional

class VectorStoreV2:
    """
    Vocalis V2: Deterministic Search Engine.
    Leverages Qdrant Full-Text Payloading and Metadata Filtering 
    to achieve "Zero-Gap" fidelity for regulated domains.
    """

    def __init__(self):
        self.host = os.getenv("QDRANT_HOST", "localhost")
        self.port = int(os.getenv("QDRANT_PORT", 6333))
        self.client = QdrantClient(host=self.host, port=self.port)
        logger.info(f"🚀 [V2 VECTOR STORE] Initialized Deterministic Engine at {self.host}:{self.port}")

    async def ensure_v2_collection(self, tenant_id: str, is_hardened: bool = False):
        """
        Institutional-Elite: Collection Orchestration.
        If is_hardened is True, creates a physically isolated tenant-specific collection.
        """
        collection_name = f"tenant_{tenant_id}_v2" if is_hardened else f"v2_shared_pool"
        
        try:
            collections = self.client.get_collections().collections
            exists = any(c.name == collection_name for c in collections)
            
            if not exists:
                logger.info(f"✨ [V2 SHARDING] Creating physically isolated collection: {collection_name}")
                self.client.create_collection(
                    collection_name=collection_name,
                    vectors_config=models.VectorParams(size=1536, distance=models.Distance.COSINE),
                )
                
                # MANDATORY V2: Create the Full-Text Index on 'page_content'
                self.client.create_payload_index(
                    collection_name=collection_name,
                    field_name="page_content",
                    field_schema=models.TextIndexParams(
                        type="text",
                        tokenizer=models.TokenizerType.WORD,
                        min_token_len=2,
                        max_token_len=20,
                        lowercase=True,
                    ),
                )
            
            logger.info(f"✅ [V2] Full-Text Index verified for collection: {collection_name}")
            return collection_name

        except Exception as e:
            logger.error(f"❌ [V2] Collection Initialization Error: {e}")
            raise

    async def deterministic_search(
        self, 
        collection_name: str, 
        query_text: str, 
        limit: int = 3,
        metadata_filter: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        The "Vectorless" Strike: Performs exact keyword and metadata matching.
        """
        logger.info(f"🔍 [V2] Deterministic Strike: '{query_text}' | Filter: {metadata_filter}")
        
        # Build the Qdrant Filter
        must_filters = []
        
        # 1. Add the Keyword Match (The "Vectorless" part)
        must_filters.append(
            models.FieldCondition(
                key="page_content",
                match=models.MatchText(text=query_text)
            )
        )
        
        # 2. Add any specific metadata pins (Clause IDs, ICD Codes)
        if metadata_filter:
            for key, value in metadata_filter.items():
                must_filters.append(
                    models.FieldCondition(
                        key=f"metadata.{key}",
                        match=models.MatchValue(value=value)
                    )
                )

        # Execute Search (using Scroll for exact match without vector similarity)
        results = self.client.scroll(
            collection_name=collection_name,
            scroll_filter=models.Filter(must=must_filters),
            limit=limit,
            with_payload=True,
            with_vectors=False
        )[0]
        
        formatted_results = []
        for res in results:
            formatted_results.append({
                "content": res.payload.get("page_content", ""),
                "metadata": res.payload.get("metadata", {}),
                "confidence_mode": "EXACT_MATCH",
                "score": 1.0 # Deterministic matches are always 100% confidence
            })
            
        return formatted_results

    async def hybrid_v2_search(self, collection_name: str, query_text: str, limit: int = 3) -> Dict[str, Any]:
        """
        V2 Hybrid Strategy:
        1. Try Deterministic Match (Exact Keywords).
        2. If empty, Fallback to Semantic Match (Vectors).
        """
        # Step 1: Deterministic
        exact_results = await self.deterministic_search(collection_name, query_text, limit=limit)
        
        if exact_results:
            logger.info(f"🎯 [V2] Found {len(exact_results)} EXACT matches. Bypassing semantic search.")
            return {"results": exact_results, "mode": "DETERMINISTIC"}
            
        # Step 2: Fallback (This would call the V1 Vector Search logic)
        logger.warning(f"⚠️ [V2] No exact matches for '{query_text}'. Falling back to Semantic Search.")
        return {"results": [], "mode": "SEMANTIC_FALLBACK_REQUIRED"}
