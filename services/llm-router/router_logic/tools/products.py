import os
from typing import Optional, List, Dict
from langchain_core.tools import tool
from loguru import logger
import qdrant_client
from qdrant_client.models import Filter, FieldCondition, MatchValue, Range

def get_qdrant_client():
    url = os.getenv("QDRANT_URL", "http://localhost:6333")
    return qdrant_client.QdrantClient(url)

@tool
def search_products(
    query: str, 
    tenant_id: str,
    min_price: Optional[float] = None, 
    max_price: Optional[float] = None,
    category: Optional[str] = None
) -> str:
    """
    Search the product catalog for items matching the user's interest.
    Use this when the user asks for 'recommendations', 'prices', or 'what do you have'.
    Args:
        query: Semantic search query (e.g., 'mountain bike')
        tenant_id: The unique identifier for the business store.
        min_price: Minimum price filter.
        max_price: Maximum price filter.
        category: Optional product category (e.g., 'Electronics', 'Apparel').
    """
    logger.info(f"🔎 [PRODUCT TOOL] Searching products for '{query}' | Tenant: {tenant_id}")
    
    try:
        from router_logic.models import dense_embed
        client = get_qdrant_client()
        collection = os.getenv("QDRANT_COLLECTION", "nomic_hybrid")
        
        # 1. Build Filter
        must_conditions = [
            FieldCondition(key="assistant", match=MatchValue(value=tenant_id)),
            FieldCondition(key="metadata.is_product", match=MatchValue(value=True))
        ]
        
        if category:
            must_conditions.append(FieldCondition(key="metadata.category", match=MatchValue(value=category)))
            
        if min_price is not None or max_price is not None:
             must_conditions.append(FieldCondition(key="metadata.price", range=Range(gte=min_price, lte=max_price)))

        # 2. Vector Search
        query_vector = dense_embed.embed_query(query)
        results = client.search(
            collection_name=collection,
            query_vector=("dense", query_vector),
            query_filter=Filter(must=must_conditions),
            limit=3
        )

        if not results:
            return "I couldn't find any products matching those criteria in our current catalog."

        # 3. Format result for the LLM
        # IMPORTANT: We return a structured string that the Frontend Widget can recognize
        formatted_results = []
        for res in results:
            p = res.payload.get("metadata", {})
            name = res.payload.get("page_content", "Product").split('\n')[0].replace("Product: ", "")
            card = f"[PRODUCT_CARD: {{id: \"{p.get('product_id')}\", name: \"{name}\", price: \"{p.get('currency', '$')}{p.get('price')}\", image: \"{p.get('image_url')}\"}}]"
            formatted_results.append(card)

        response = "I found these options for you:\n\n" + "\n\n".join(formatted_results)
        return response

    except Exception as e:
        logger.error(f"Product search failed: {e}")
        return "I'm having trouble accessing the product catalog right now. Please try again in a moment."
