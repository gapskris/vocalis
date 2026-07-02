from langchain_core.tools import tool
from loguru import logger
import httpx
from router_logic.config import settings

@tool
async def search_the_web(query: str) -> str:
    """
    Query the live internet (via Tavily Search) to find real-time information 
    that is NOT available in the internal RAG knowledge base.
    """
    logger.info(f"🌐 [WEB SEARCH] Live Querying Tavily for: '{query}'")
    
    api_key = settings.TAVILY_API_KEY
    
    # Check if we are still in mock mode
    if api_key == "tv_test_mock" or not api_key:
        logger.warning("⚠️ [WEB SEARCH] Tavily API Key not found. Falling back to Sandbox Mode.")
        return f"Web Search Result (Sandbox) for '{query}': According to recent live articles, the current data indicates strong performance trends and breaking news relevant to your query. [Note: Add TAVILY_API_KEY to .env for live results]"

    url = "https://api.tavily.com/search"
    payload = {
        "api_key": api_key,
        "query": query,
        "search_depth": "smart",
        "include_answer": True,
        "max_results": 3
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload)
            if response.status_code != 200:
                logger.error(f"❌ [WEB SEARCH] Tavily Error: {response.text}")
                return f"Error: Web search service returned status {response.status_code}."
                
            data = response.json()
            results = data.get("results", [])
            
            formatted_results = []
            for res in results:
                formatted_results.append(f"Source: {res['url']}\nTitle: {res['title']}\nSnippet: {res['content'][:500]}")
                
            summary = "\n\n---\n\n".join(formatted_results)
            answer = data.get("answer", "")
            
            final_output = f"Web Search Results for '{query}':\n\n{summary}"
            if answer:
                final_output = f"Executive Summary: {answer}\n\n" + final_output
                
            return final_output

    except Exception as e:
        logger.error(f"❌ [WEB SEARCH] Unexpected error: {e}")
        return f"Error: An unexpected error occurred during web search: {str(e)}"
