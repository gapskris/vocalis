from langchain_core.tools import tool
from loguru import logger
import httpx
from router_logic.config import settings
from router_logic.v2.router_v2 import RouterV2

@tool
async def search_knowledge_base(query: str, assistant: str, tenant_id: int, vertical: str = "general") -> str:
    """
    Search the private knowledge base for information about a specific query.
    Always use this tool if the user asks a question about your business, policies, or technical data.
    Specify the 'vertical' (e.g., 'legal', 'medical', 'finance') if known for high-precision V2 retrieval.
    """
    logger.info(f"🔍 [RAG TOOL] V2-Aware Query: '{query}' for Vertical: {vertical}")
    
    # Institutional-Elite: Version Routing
    url = RouterV2.get_rag_endpoint(vertical)
    
    headers = {"X-API-Key": settings.RAG_API_KEY}
    
    # Form data compatible with both V1 and V2
    data = {
        "assistant": assistant,
        "query": query,
        "tenant_id": tenant_id,
        "vertical": vertical
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, data=data, headers=headers)
            
            if response.status_code != 200:
                logger.error(f"❌ [RAG TOOL] RAG Service returned {response.status_code}: {response.text}")
                return f"Error: The knowledge base service is currently unavailable (Status {response.status_code})."
                
            result = response.json()
            context = result.get("context", "")
            
            if not context:
                return f"No relevant information found in the knowledge base for: {query}."
            
            # Audit V2 Success
            if result.get("mode") == "DETERMINISTIC":
                logger.info("🎯 [RAG TOOL] EXACT MATCH retrieved via V2 Engine.")
                context = f"[SOURCE: DETERMINISTIC FIDELITY]\n{context}"
            
            return context
            
    except Exception as e:
        logger.error(f"❌ [RAG TOOL] Unexpected error: {e}")
        return f"Error: An unexpected error occurred during search: {str(e)}"
