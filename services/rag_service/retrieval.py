from fastapi import APIRouter, Form, Request, BackgroundTasks
from typing import Optional
import json
from utils.logger import logger
from fastapi.concurrency import run_in_threadpool
from indexer import retrieve, load_config
from limiter_config import limiter

router = APIRouter()

async def retrieve_for_assistant(assistant: str, query: str, top_k: Optional[int] = None, bot_name: Optional[str] = None, user_metadata: Optional[dict] = None):
    """Retrieve documents using LangChain retriever with configurable top_k and ABAC filters."""

    config = load_config(assistant)
    
    # Override top_k if specified
    if top_k is not None:
        config["top_k"] = top_k
    
    # Run blocking retrieve in threadpool
    return await run_in_threadpool(retrieve, assistant, query, config, bot_name, user_metadata)

@router.post("/query")
@limiter.limit("60/minute")
async def query_endpoint(
    request: Request,
    background_tasks: BackgroundTasks,
    assistant: str = Form(...),
    query: str = Form(...),
    top_k: Optional[int] = Form(None),
    bot_name: Optional[str] = Form(None),
    tenant_id: Optional[int] = Form(None),
    user_metadata: Optional[str] = Form(None) # Added for Phase 102 ABAC (JSON string)
):
    """
    Query endpoint that retrieves relevant documents using LangChain retriever.
    Returns results with snippets and metadata for context assembly.
    """
    from core.config import settings
    from core.models import provider
    from utils.audit_client import log_audit_event_remote
    
    # Parse user_metadata for Phase 102 ABAC
    parsed_metadata = None
    if user_metadata:
        try:
            parsed_metadata = json.loads(user_metadata)
        except Exception as e:
            logger.error(f"Failed to parse user_metadata JSON: {e}")

    if provider == "openai":
        embedding_model = settings.OPENAI_EMBEDDING_MODEL
    else:
        embedding_model = settings.OLLAMA_EMBEDDING_MODEL
    logger.info("[Configuration] Embedding Model: {} (Provider: {}) [Source: Config]", embedding_model, provider)
    
    # Stage 1: Retrieval (with ABAC filters)
    result = await retrieve_for_assistant(assistant, query, top_k, bot_name, parsed_metadata)
    
    # Assemble context from results for LLM consumption
    context_parts = []
    source_info = []
    for idx, res in enumerate(result.get("results", []), 1):
        source = res.get("source", "Unknown")
        snippet = res.get("snippet", "")
        chunk_id = res.get("chunk_id", f"c{idx}")
        # Zero Gap Fidelity: Use formal XML-style or bracketed markers for citations
        context_parts.append(f"<document id='{chunk_id}' source='{source}'>\n{snippet}\n</document>")
        source_info.append({"source": source, "score": res.get("score"), "chunk_id": chunk_id})
    
    context = "\n".join(context_parts)
    
    # Phase 100: Remote Audit Log to BFF
    if tenant_id:
        try:
             # We fire-and-forget this to minimize latency
             background_tasks.add_task(
                 log_audit_event_remote,
                 tenant_id=tenant_id,
                 action="RAG_RETRIEVAL",
                 resource_type="bot",
                 resource_id=assistant,
                 metadata={
                     "query": query,
                     "bot_name": bot_name,
                     "sources_accessed": source_info,
                     "context_length": len(context),
                     "abac_applied": bool(parsed_metadata)
                 }
             )
        except Exception as e:
            logger.error(f"Failed to queue remote audit log: {e}")

    # Return both structured results and assembled context
    return {
        **result,
        "context": context,
        "context_length": len(context)
    }
