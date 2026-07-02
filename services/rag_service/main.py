import os
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Depends, Request
from dotenv import load_dotenv
from utils.logger import logger, setup_logging
import qdrant_client
from qdrant_client.models import Distance, VectorParams, SparseVectorParams, SparseIndexParams
from langchain_qdrant import QdrantVectorStore

from core.security import get_api_key
from limiter_config import limiter
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from core.cache import invalidate_cache
from ingest import router as ingest_router
from retrieval import router as retrieval_router
from routers.tools import router as tools_router
from otel_prom import setup_otel_prom

from core.config import settings

# Standardize logging
setup_logging("rag-service")

# Global vectorstore variable
vectorstore = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Modern lifespan handler for startup and shutdown."""
    global vectorstore
    logger.info("[Startup] Vocalis RAG SERVICE API is starting...")
    
    import asyncio
    await asyncio.sleep(1) # Reduced sleep
    
    try:
        qdrant = get_qdrant_client()
        QDRANT_COLLECTION = settings.QDRANT_COLLECTION
        collections = [c.name for c in qdrant.get_collections().collections]
        
        if QDRANT_COLLECTION not in collections:
            logger.info(f"[Startup] Creating collection '{QDRANT_COLLECTION}'...")
            qdrant.create_collection(
                collection_name=QDRANT_COLLECTION,
                vectors_config={
                    "dense": VectorParams(size=settings.RAG_DENSE_DIMENSION, distance=Distance.COSINE)
                },
                sparse_vectors_config={
                    "sparse": SparseVectorParams(index=SparseIndexParams(on_disk=True))
                }
            )
        else:
            logger.info(f"[Startup] Collection '{QDRANT_COLLECTION}' exists.")
    except Exception as e:
        logger.error(f"[Startup] Error checking/creating collection: {e}")

    try:
        from core.models import get_sparse_model, get_reranker
        logger.info("[Startup] Warmup models...")
        get_sparse_model()
        get_reranker()
    except Exception as model_err:
        logger.warning(f"[Startup] Non-critical error loading models: {model_err}")

    try:
        from core.models import dense_embed
        
        vectorstore = QdrantVectorStore.from_existing_collection(
            collection_name=settings.QDRANT_COLLECTION,
            url=settings.QDRANT_URL,
            embedding=dense_embed,
            validate_collection_config=False,
            vector_name="dense"
        )
        logger.info("[Startup] Vector store initialized.")
    except Exception as e:
        logger.error(f"[Startup] Error initializing vector store: {e}")

    yield
    logger.info("[Shutdown] Vocalis RAG SERVICE API is stopping.")

app = FastAPI(title="RAG Service", version="1.0.0", lifespan=lifespan)
setup_otel_prom(app)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.middleware("http")
async def add_trace_id_to_logging(request: Request, call_next):
    import time
    trace_id = request.headers.get("X-Trace-ID", f"internal_{int(time.time())}")
    with logger.contextualize(trace_id=trace_id):
        response = await call_next(request)
        response.headers["X-Trace-ID"] = trace_id
        return response

app.include_router(ingest_router, dependencies=[Depends(get_api_key)])
app.include_router(retrieval_router, dependencies=[Depends(get_api_key)])
app.include_router(tools_router, dependencies=[Depends(get_api_key)])

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/task/{task_id}")
async def get_task_status(task_id: str):
    from worker import app as celery_app
    from celery.result import AsyncResult
    result = AsyncResult(task_id, app=celery_app)
    response = {"task_id": task_id, "status": result.status}
    if result.status == 'SUCCESS': response["result"] = result.result
    elif result.status == 'FAILURE': response["error"] = str(result.info)
    return response

def get_qdrant_client():
    return qdrant_client.QdrantClient(settings.QDRANT_URL)

@app.post("/api/cache/clear", dependencies=[Depends(get_api_key)])
async def clear_rag_cache(assistant: Optional[str] = None):
    invalidate_cache(assistant)
    return {"status": "ok", "assistant": assistant or "all"}

@app.post("/api/manage/purge_tenant", dependencies=[Depends(get_api_key)])
async def purge_tenant_data(request: Request):
    """
    Enterprise Phase: GDPR 'Right to be Forgotten'.
    Deletes all points in Qdrant filtered by tenant_id.
    """
    try:
        body = await request.json()
        tenant_id = body.get("tenant_id")
        if not tenant_id:
            from fastapi import HTTPException
            raise HTTPException(status_code=400, detail="tenant_id required")
            
        from qdrant_client.models import Filter, FieldCondition, MatchValue
        qdrant = get_qdrant_client()
        
        # Invariant 1: Metadata Filtering (tenant_id is the key)
        result = qdrant.delete(
            collection_name=settings.QDRANT_COLLECTION,
            points_selector=Filter(
                must=[
                    FieldCondition(key="metadata.tenant_id", match=MatchValue(value=tenant_id))
                ]
            )
        )
        
        logger.warning(f"🚨 [GDPR] Purged tenant {tenant_id} from Qdrant. Result: {result}")
        return {"status": "success", "tenant_id": tenant_id}
    except Exception as e:
        logger.error(f"[GDPR] Purge failed: {e}")
        from fastapi.responses import JSONResponse
        return JSONResponse({"status": "error", "message": str(e)}, status_code=500)

# --- VOCALIS V2: DETERMINISTIC ENDPOINTS ---
from v2.vector_store_v2 import VectorStoreV2
from v2.ingestor_v2 import IngestorV2
from v2.fidelity_controller_v2 import FidelityControllerV2
from fastapi import Form

v2_store = VectorStoreV2()
v2_ingestor = IngestorV2()
v2_fidelity = FidelityControllerV2()

@app.post("/v2/query")
async def query_v2(
    query: str = Form(...),
    assistant: str = Form(...),
    tenant_id: str = Form(...),
    vertical: str = Form("general"),
    api_key: str = Depends(get_api_key)
):
    """
    V2 Deterministic Query Gateway (Fidelity Enforced).
    Prioritizes exact keyword matches and enforces domain rules.
    """
    logger.info(f"🔍 [V2 API] Governed Query for Tenant: {tenant_id} | Vertical: {vertical}")
    
    # Execute Governed Search Strike
    search_result = await v2_fidelity.execute_governed_search(
        query=query,
        vertical=vertical,
        assistant_id=assistant,
        tenant_id=tenant_id
    )
    
    # Audit Fidelity Score
    f_score = v2_fidelity.audit_fidelity_score(search_result["results"], vertical)
    
    return {
        "status": "success",
        "mode": search_result["mode"],
        "fidelity_score": f_score,
        "context": "\n\n".join([r["content"] for r in search_result["results"]]) if search_result["results"] else "",
        "v2_metadata": [r["metadata"] for r in search_result["results"]]
    }

@app.post("/v2/ingest")
async def ingest_v2(
    text: str = Form(...),
    assistant: str = Form(...),
    tenant_id: str = Form(...),
    vertical: str = Form("general"),
    metadata_json: str = Form("{}"),
    api_key: str = Depends(get_api_key)
):
    """
    V2 Structured Ingestion Gateway.
    Harvests domain markers (Legal/Medical) during the ingest strike.
    """
    logger.info(f"📥 [V2 API] Structured Ingest for Tenant: {tenant_id} | Vertical: {vertical}")
    
    import json
    metadata = json.loads(metadata_json)
    collection_name = f"tenant_{tenant_id}_bot_{assistant}"
    
    result = await v2_ingestor.ingest_document_v2(
        text=text,
        collection_name=collection_name,
        vertical=vertical,
        metadata=metadata
    )
    
    return {
        "status": "success",
        "v2_status": result["status"],
        "markers_harvested": result["markers_found"]
    }
