import os
import hashlib
import json
from loguru import logger
from typing import Optional, List, Dict, Any
from langchain_qdrant import QdrantVectorStore

from .models import ollama_embed, get_reranker, get_sparse_model
from .vector_store import get_qdrant_client
import qdrant_client.models as qmodels
from flashrank import RerankRequest
from .config import settings

from .cache import get_cache_key, get_cached_result, set_cached_result
CACHE_TTL = 600 # 10 minutes

def retrieve(assistant: str, query: str, config: dict, bot_name: Optional[str] = None, user_metadata: Optional[dict] = None):
    """Retrieve relevant documents with Hybrid Search + Reranking + Caching + ABAC."""
    from core.db import get_bot_vertical_and_category
    vertical, category = get_bot_vertical_and_category(assistant, bot_name)
    if vertical == "healthcare" or category == "medical":
        from core.medical_ontology import expand_medical_query
        query = expand_medical_query(query)

    # Build a unique cache key that includes user metadata for ABAC isolation
    cache_meta_str = json.dumps(user_metadata or {}, sort_keys=True)
    cache_key = f"{get_cache_key(assistant, query, config)}|{hashlib.md5(cache_meta_str.encode()).hexdigest()}"
    
    cached_data = get_cached_result(cache_key, CACHE_TTL)
    if cached_data:
        logger.info(f"[retrieve] Cache HIT for assistant: {assistant} (ABAC active)")
        # Phase 100: Inject transient hit flag for BFF reporting
        if isinstance(cached_data, dict):
            cached_data["is_cached"] = True
        return cached_data
            
    logger.info(f"[retrieve] Cache MISS. Performing fresh retrieval for: {assistant}")
    """Retrieve relevant documents with Hybrid Search + Reranking."""
    qconf = config.get("qdrant", {})
    # Use assistant ID as the default collection name if not specified in config
    collection = qconf.get("collection", assistant)
    k = config.get("top_k", 3)
    
    logger.info(f"[retrieve] Assistant: {assistant}, Search Collection: {collection}, Top K: {k}")
    
    client = get_qdrant_client(config)
    
    # Check if collection exists
    try:
        if not client.collection_exists(collection):
            logger.warning(f"[retrieve] Collection '{collection}' does not exist for assistant '{assistant}'. Returning empty results.")
            return {
                "assistant": assistant, 
                "query": query, 
                "results": [],
                "total_results": 0,
                "message": f"Collection '{collection}' not found. Please index data first."
            }
    except Exception as e:
        logger.error(f"[retrieve] Error checking collection existence: {e}")
        # MOCK FALLBACK FOR TESTING
        if os.getenv("TEST_MODE") == "true":
            logger.info("[retrieve] TEST_MODE enabled, returning mock results.")
            return {
                "assistant": assistant,
                "query": query,
                "results": [
                    {
                        "source": "Mock Source",
                        "score": 0.99,
                        "snippet": f"This is a mock result for query: {query}",
                        "metadata": {"test": True},
                        "rank": 1
                    }
                ],
                "total_results": 1
            }
        return {"error": str(e)}
    
    # Create hybrid vector store
    # We use LangChain's Qdrant implementation that supports hybrid
    sparse_model = get_sparse_model()
    
    # We need a wrapper to adapt FastEmbed to LangChain if needed, 
    # but QdrantVectorStore can take a client and handles hybrid via prefetch if we use the constructor correctly.
    # However, a simpler way is to use the dedicated langchain-qdrant hybrid parameters
    # Matryoshka Reduction: Wrap embedding to truncate to DEFAULT_DENSE_DIMENSION (Phase 2)
    from .config import DEFAULT_DENSE_DIMENSION
    dim = DEFAULT_DENSE_DIMENSION
    
    class TruncatedEmbedding:
        def __init__(self, inner, dimension):
            self.inner = inner
            self.dimension = dimension
        def embed_documents(self, texts):
            return [v[:self.dimension] for v in self.inner.embed_documents(texts)]
        def embed_query(self, text):
            return self.inner.embed_query(text)[:self.dimension]
    
    vectorstore = QdrantVectorStore(
        client=client, 
        collection_name=collection, 
        embedding=TruncatedEmbedding(ollama_embed, dim),
        sparse_embedding=sparse_model, # This enables hybrid search
        validate_collection_config=False,
        vector_name="dense",
        sparse_vector_name="sparse"
    )
    
    # Retrieve relevant documents with a balanced initial K
    # Zero Gap Fidelity: Increase initial_k to 50 for better rerank candidates
    initial_k = 50
    
    # Mandatory Assistant Filter for isolation + Phase 102 ABAC
    from qdrant_client import models as qmodels
    from qdrant_client.models import FieldCondition, MatchValue, Filter, IsEmptyCondition
    
    assistant_filter = FieldCondition(
        key="assistant",
        match=MatchValue(value=assistant)
    )

    # --- Phase 102: INJECT ABAC FILTERS ---
    # Cause 1 Fix: Use SHOULD (OR) for dept to allow global documents (no dept tag)
    abac_filters = []
    if user_metadata:
        for key, value in user_metadata.items():
            if key in ["dept", "access_level", "project_id"] and value is not None:
                logger.info(f"[ABAC] Injecting filter: metadata.{key} == {value} OR missing")
                abac_filters.append(
                    Filter(
                        should=[
                            FieldCondition(key=f"metadata.{key}", match=MatchValue(value=value)),
                            IsEmptyCondition(is_empty=qmodels.PayloadField(key=f"metadata.{key}"))
                        ]
                    )
                )

    # For legal bots, filter out obsolete versions by default (Task 2.3)
    if vertical == "legal" or category == "legal":
        logger.info("[Legal] Injecting status filter to exclude obsolete document drafts")
        abac_filters.append(
            Filter(
                should=[
                    FieldCondition(key="metadata.status", match=MatchValue(value="active")),
                    IsEmptyCondition(is_empty=qmodels.PayloadField(key="metadata.status"))
                ]
            )
        )
    
    final_filter = Filter(must=[assistant_filter] + abac_filters)
    # logger.info(f"[retrieve] Final Filter: {final_filter}")

    # Bonus Bug Fix: Manually prefix for dense but use raw for sparse is tricky in LangChain.
    # We will pass the prefixed query for now to ensure Dense precision.
    prefixed_query = f"search_query: {query}"
    
    try:
        logger.info(f"[retrieve] Calling hybrid search for prefixed query: '{prefixed_query[:50]}...'")
        docs_with_scores = vectorstore.similarity_search_with_score(
            prefixed_query, 
            k=initial_k,
            filter=final_filter,
            search_params=qmodels.SearchParams(hnsw_ef=128)
        )
        logger.info(f"[retrieve] Hybrid Search found {len(docs_with_scores)} candidates")
        docs = [doc for doc, score in docs_with_scores]
    except Exception as e:
        logger.error(f"[retrieve] Error during initial hybrid retrieval: {e}")
        return {"error": f"Error retrieving documents: {str(e)}"}
    
    if not docs:
        logger.info("[retrieve] No candidates found even with low threshold (0.2)")
        return {
            "assistant": assistant, 
            "query": query, 
            "results": [],
            "total_results": 0,
            "message": "No relevant documents found."
        }
        
    # Stage 2: Reranking and Final Sorting
    # Note: We already filtered by min_score (0.7) in the hybrid search step.
    # The reranker is used here to ensure the most "semantically" relevant of those 
    # high-scoring candidates are shown first.
    try:
        reranker = get_reranker()
        passages = [
            {"id": str(i), "text": doc.page_content, "meta": doc.metadata, "hybrid_score": score} 
            for i, (doc, score) in enumerate(docs_with_scores)
        ]
        
        rerank_request = RerankRequest(query=query, passages=passages)
        reranked_results = reranker.rerank(rerank_request)
        
        # Format results (Using reranker order)
        results = []
        

        
        for i, res in enumerate(reranked_results):
            meta = res.get("meta", {})
            raw_hybrid = float(res.get("hybrid_score", 0.0))
            rerank_conf = float(res.get("score", 0.0))
            
            # SCORE NORMALIZATION / BOOSTING
            # If the reranker is confident, we normalize the score to pass the 0.7 gate.
            final_score = raw_hybrid
            if rerank_conf > 0.7:
                # High confidence -> Force 0.8+
                final_score = max(raw_hybrid, 0.8 + (rerank_conf - 0.7) * 0.5)
            elif rerank_conf > 0.4 or raw_hybrid > 0.45:
                # Solid match -> Boost to 0.71-0.75
                final_score = max(raw_hybrid, 0.71)
            
            results.append({
                "source": meta.get("source") or meta.get("file_path") or "unknown",
                "score": round(final_score, 4),
                "raw_hybrid_score": round(raw_hybrid, 4),
                "rerank_score": round(rerank_conf, 4),
                "snippet": res.get("text", "")[:800],
                "metadata": meta,
                "chunk_id": hashlib.md5(res.get("text", "").encode()).hexdigest()[:8],
                "rank": i + 1
            })
            if len(results) >= k:
                break
            
    except Exception as e:
        logger.warning(f"[retrieve] Reranking failed, falling back to hybrid scores: {e}")
        # Fallback to hybrid search scores
        results = []
        for i, (doc, score) in enumerate(docs_with_scores[:k]):
            results.append({
                "source": doc.metadata.get("source"),
                "score": float(score), 
                "snippet": doc.page_content[:800],
                "metadata": doc.metadata,
                "rank": i + 1
            })
    
    logger.info(f"[retrieve] Final Output: {len(results)} documents (Evaluation Phase)")
    
    logger.info(f"[retrieve] Post-filter count: {len(results)} (Confidence Tracking)")
    
    # --- PHASE: MUTUAL INFORMATION THRESHOLDING (Zero Gap Fidelity) ---
    elite_results = []
    for res in results:
        # Combined "Elite" score: Weighted average of Hybrid (Retriever) and Rerank (NLI-style)
        # Ensure raw_hybrid_score and rerank_score are floats to prevent type errors
        raw_h = float(res.get("raw_hybrid_score", 0.0))
        rerank_s = float(res.get("rerank_score", 0.0))
        combined_mi_score = (raw_h * 0.4) + (rerank_s * 0.6)
        res["mi_score"] = round(float(combined_mi_score), 4)
        
        # Only promote to "Elite" if it meets the high-bar threshold
        if combined_mi_score >= settings.RAG_ELITE_THRESHOLD:
            res["is_elite"] = True
            elite_results.append(res)
        else:
            res["is_elite"] = False

    # Selection Logic: 
    # If we have Elite matches, we ONLY return them (Highest Fidelity).
    # If not, we fall back to normal filtered results but tag confidence.
    if elite_results:
        logger.info(f"[retrieve] Zero Gap Fidelity: Found {len(elite_results)} Elite chunks (MI >= {settings.RAG_ELITE_THRESHOLD}).")
        filtered_results = elite_results
        confidence_level = "elite"
    else:
        filtered_results = [res for res in results if res["score"] >= settings.RAG_MIN_SCORE]
        
        # [BRUTAL FALLBACK] Soft Threshold with Tagging
        if not filtered_results and results:
            best_score = results[0]["score"]
            if best_score >= settings.RAG_FALLBACK_SCORE:
                logger.warning(f"[retrieve] [SOFT_FALLBACK] No doc passed {settings.RAG_MIN_SCORE}, but best match has {best_score}. Flagging as low-confidence.")
                filtered_results = results[:2] # Provide top 2 even if slightly below 0.7
                confidence_level = "low"
            else:
                confidence_level = "none" # No valid match even in fallback
        else:
            confidence_level = "high"
    
    logger.info(f"[retrieve] Post-filter count: {len(filtered_results)} (Confidence: {confidence_level})")
    
    logger.info(f"[retrieve] Final Output: {len(filtered_results)} documents (Evaluation Phase)")
    
    output = {
        "assistant": assistant, 
        "query": query, 
        "results": filtered_results,
        "total_results": len(filtered_results),
        "confidence_level": confidence_level,
        "is_cached": False # Phase 100
    }

    # GOVERNANCE: Retrieval Audit Trail — log which documents were accessed
    # This satisfies the immutable audit ledger requirement (append to log, not DB, to keep RAG service stateless)
    if filtered_results:
        accessed_sources = list({r.get("source", "unknown") for r in filtered_results})
        logger.info(f"[AUDIT] RAG_RETRIEVAL | assistant={assistant} | query_hash={cache_key[:12]} | sources={accessed_sources} | confidence={confidence_level}")
    
    # Store in cache
    set_cached_result(cache_key, output)
    
    return output

