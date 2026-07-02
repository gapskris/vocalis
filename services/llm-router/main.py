import os
import json
import time
import asyncio
import logging
from typing import List, Optional

from fastapi import FastAPI, Request, Depends, HTTPException
from starlette.responses import StreamingResponse, JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from loguru import logger
from router_logic.config import settings

# NFR-MAINT-003: Sentry Integration
if settings.SENTRY_DSN:
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        integrations=[FastApiIntegration()],
        traces_sample_rate=1.0,
        environment=settings.ENVIRONMENT
    )
    logger.info("[Monitoring] Sentry initialized for LLM Router.")
    
# NFR-MAINT-005: Persistent File Logging
logger.add("router_debug.log", rotation="500 MB", level="DEBUG")
logger.info("[Startup] Persistent file logging active: router_debug.log")

# Core Modules
from router_logic.security import get_api_key, check_budget
from router_logic.memory import get_session_history
from router_logic.router import get_provider_chain, safety_check, estimate_cost, retry_with_backoff
from router_logic.validation import ChatRequest, StreamRequest, SentimentRequest, TopicRequest
from router_logic.cache import cache
from router_logic.models import ollama_embed
from router_logic.circuit import registry as circuit_registry
from router_logic.guardrails.clinical_safety import ClinicalSafetyGuardrail
from router_logic.guardrails.privilege import PrivilegeShield
from router_logic.guardrails.fiducial_safety import FiducialShield

# Start app WITHOUT global dependencies to allow public /health
app = FastAPI(title="LLM Router")

# API Key security scheme
API_KEY_HEADER = Depends(get_api_key)

# Rate limiting configuration
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.middleware("http")
async def add_trace_id_to_logging(request: Request, call_next):
    trace_id = request.headers.get("X-Trace-ID", f"internal_{int(time.time())}")
    with logger.contextualize(trace_id=trace_id):
        response = await call_next(request)
        response.headers["X-Trace-ID"] = trace_id
        return response

# Print a log on startup
@app.on_event("startup")
async def startup_event():
    logger.info("[Startup] Vocalis LLM_ROUTER API is running.")
    logger.info("[Startup] Using Modular Core Architecture (Router, Memory, Security)")
    logger.info("[Startup] Rate limiting enabled: 60/minute per endpoint")
    
# Minimal OpenTelemetry/Prometheus integration
try:
    from otel_prom import setup_otel_prom
    setup_otel_prom(app)
except Exception as e:
    if os.getenv("OTEL_DEBUG"):
        logger.error(f"otel/prom setup failed: {e}")
# NFR-MAINT-005: Loguru Standardization
import logging
import sys

class InterceptHandler(logging.Handler):
    def emit(self, record):
        # Get corresponding Loguru level if it exists
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        # Find caller from where originated the logged message
        frame, depth = logging.currentframe(), 2
        while frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())

# Intercept all logs (RAG Cache / LLM Providers)
logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
std_logger = logging.getLogger("llm-router-std")

# NFR-MAINT-005: Metrics
from opentelemetry import metrics
meter = metrics.get_meter("llm-router")
token_counter = meter.create_counter(
    "llm_token_usage",
    unit="tokens",
    description="Number of tokens processed by LLM provider"
)

import os
import json
import time
import asyncio
import logging
from typing import List, Optional

from fastapi import FastAPI, Request, Depends, HTTPException
from starlette.responses import StreamingResponse, JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from loguru import logger
from router_logic.config import settings

# NFR-MAINT-003: Sentry Integration
if settings.SENTRY_DSN:
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        integrations=[FastApiIntegration()],
        traces_sample_rate=1.0,
        environment=settings.ENVIRONMENT
    )
    logger.info("[Monitoring] Sentry initialized for LLM Router.")
    
# NFR-MAINT-005: Persistent File Logging
logger.add("router_debug.log", rotation="500 MB", level="DEBUG")
logger.info("[Startup] Persistent file logging active: router_debug.log")

# Core Modules
from router_logic.security import get_api_key, check_budget
from router_logic.memory import get_session_history
from router_logic.router import get_provider_chain, safety_check, estimate_cost, retry_with_backoff, invoke_with_fallback
from router_logic.validation import ChatRequest, StreamRequest, SentimentRequest, TopicRequest
from router_logic.cache import cache
from router_logic.models import ollama_embed
from router_logic.circuit import registry as circuit_registry

# Start app WITHOUT global dependencies to allow public /health
app = FastAPI(title="LLM Router")

# API Key security scheme
API_KEY_HEADER = Depends(get_api_key)
BUDGET_GUARD = Depends(check_budget)

# Rate limiting configuration
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.middleware("http")
async def add_trace_id_to_logging(request: Request, call_next):
    trace_id = request.headers.get("X-Trace-ID", f"internal_{int(time.time())}")
    with logger.contextualize(trace_id=trace_id):
        response = await call_next(request)
        response.headers["X-Trace-ID"] = trace_id
        return response

# Print a log on startup
@app.on_event("startup")
async def startup_event():
    logger.info("[Startup] Vocalis LLM_ROUTER API is running.")
    logger.info("[Startup] Using Modular Core Architecture (Router, Memory, Security)")
    logger.info("[Startup] Rate limiting enabled: 60/minute per endpoint")
    
# Minimal OpenTelemetry/Prometheus integration
try:
    from otel_prom import setup_otel_prom
    setup_otel_prom(app)
except Exception as e:
    if os.getenv("OTEL_DEBUG"):
        logger.error(f"otel/prom setup failed: {e}")
# NFR-MAINT-005: Loguru Standardization
import logging
import sys

class InterceptHandler(logging.Handler):
    def emit(self, record):
        # Get corresponding Loguru level if it exists
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        # Find caller from where originated the logged message
        frame, depth = logging.currentframe(), 2
        while frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())

# Intercept all logs (RAG Cache / LLM Providers)
logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
std_logger = logging.getLogger("llm-router-std")

# NFR-MAINT-005: Metrics
from opentelemetry import metrics
meter = metrics.get_meter("llm-router")
token_counter = meter.create_counter(
    "llm_token_usage",
    unit="tokens",
    description="Number of tokens processed by LLM provider"
)

@app.get("/health")
async def health():
    return {"status": "ok"}

# [Feature #2] Sentiment Analysis
@app.post("/api/analyze/sentiment", dependencies=[API_KEY_HEADER])
@limiter.limit("60/minute")
async def analyze_sentiment_endpoint(request: Request, req: SentimentRequest):
    try:
        from router_logic.analysis.sentiment import analyze_sentiment
        trace_id = request.headers.get("X-Trace-ID", "internal_sentiment")
        sentiment = await analyze_sentiment(req.transcript, provider=req.provider, model_name=req.model_name, api_key=req.api_key, trace_id=trace_id)
        return {"sentiment": sentiment}
    except Exception as e:
        logger.error(f"Sentiment failed: {e}")
        return JSONResponse({"sentiment": "Neutral", "error": str(e)}, status_code=500)

@app.post("/api/analyze/topics", dependencies=[API_KEY_HEADER])
@limiter.limit("20/minute")
async def analyze_topics_endpoint(request: Request, req: TopicRequest):
    try:
        from router_logic.analysis.topic_cluster import analyze_topics
        trace_id = request.headers.get("X-Trace-ID", "internal_topics")
        return await analyze_topics(req.transcripts, provider=req.provider, model_name=req.model_name, api_key=req.api_key, trace_id=trace_id)
    except Exception as e:
        logger.error(f"Topic analysis failed: {e}")
        return JSONResponse({"summary": "Error", "top_issues": [], "gap_analysis": str(e)}, status_code=500)

# [Elite Phase] GDPR Vector Purge
@app.post("/api/manage/purge_tenant", dependencies=[API_KEY_HEADER])
@limiter.limit("5/minute")
async def purge_tenant_endpoint(request: Request):
    try:
        body = await request.json()
        tenant_id = body.get("tenant_id")
        if not tenant_id: raise HTTPException(status_code=400, detail="tenant_id required")
        from router_logic.optimizer import purge_vector_data
        result = await purge_vector_data(tenant_id)
        return {"status": "success", "purged": result}
    except Exception as e:
        logger.error(f"Vector Purge failed: {e}")
        return JSONResponse({"status": "failed", "error": str(e)}, status_code=500)

# [Elite Phase] Circuit Breaker HUD
@app.get("/api/manage/circuits", dependencies=[API_KEY_HEADER])
@limiter.limit("30/minute")
async def get_circuits(request: Request, ):
    from router_logic.circuit import registry
    data = {name: {"state": c.state.value, "failures": c.failure_count} for name, c in registry._circuits.items()}
    return data

# [Elite Phase] Agentic Resumption (Stateful HITL)
@app.post("/api/agent/resume", dependencies=[API_KEY_HEADER])
@limiter.limit("20/minute")
async def resume_agent(request: Request):
    try:
        body = await request.json()
        thread_id = body.get("thread_id")
        if not thread_id: raise HTTPException(status_code=400, detail="thread_id required")
        from router_logic.router import get_provider_chain
        chain = get_provider_chain(settings.SYSTEM_DEFAULT_PROVIDER, thread_id, use_tools=True)
        logger.info(f"🚀 [HITL] Resuming agent for thread {thread_id}")
        res = await chain.ainvoke(None, config={"configurable": {"thread_id": thread_id, "session_id": thread_id}})
        if isinstance(res, dict) and "messages" in res:
            ans = res["messages"][-1].content
        return {"answer": ans, "status": "resumed"}
    except Exception as e:
        logger.error(f"Resumption failed: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)

# [Elite Phase] HITL Rejection Queue
@app.post("/api/agent/reject", dependencies=[API_KEY_HEADER])
@limiter.limit("20/minute")
async def reject_agent(request: Request):
    try:
        body = await request.json()
        thread_id = body.get("thread_id")
        if not thread_id: raise HTTPException(status_code=400, detail="thread_id required")
        
        from database import SessionLocal
        from models import ToolApproval
        db = SessionLocal()
        try:
            approval = db.query(ToolApproval).filter(ToolApproval.conversation_id == thread_id, ToolApproval.status == "pending").first()
            if approval:
                approval.status = "rejected"
                db.commit()
            return {"status": "rejected", "message": "Agent execution terminated by Admin."}
        finally: db.close()
    except Exception as e:
        logger.error(f"Rejection failed: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)

# [Elite Phase] Audit Verification (The 'Green Tick' HUD)
# [Elite Phase] Asynchronous Action Bus Callback (Pillar 4)
@app.post("/api/tasks/{task_id}/complete", dependencies=[API_KEY_HEADER])
@limiter.limit("20/minute")
async def complete_task(task_id: int, request: Request):
    try:
        body = await request.json()
        result = body.get("result")
        if not result: raise HTTPException(status_code=400, detail="result required")
        
        from database import SessionLocal
        from models import TaskOutbox
        db = SessionLocal()
        try:
            task = db.query(TaskOutbox).filter(TaskOutbox.id == task_id).first()
            if not task: raise HTTPException(status_code=404, detail="Task not found")
            
            task.status = "completed"
            task.result = result
            task.completed_at = datetime.utcnow()
            db.commit()
            
            logger.info(f"✅ [ACTION BUS] Task {task_id} completed. Signaling thread {task.thread_id} for resumption.")
            return {"status": "success", "message": "Task completed. Agent may now resume."}
        finally: db.close()
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
# [Elite Phase] PII Incident Observability
@app.get("/api/manage/pii-stats", dependencies=[API_KEY_HEADER])
@limiter.limit("10/minute")
async def get_pii_stats(request: Request):
    try:
        tenant_id = request.query_params.get("tenant_id")
        if not tenant_id: raise HTTPException(status_code=400, detail="tenant_id required")
        
        from database import SessionLocal
        from models import AuditLedger
        from sqlalchemy import func
        
        db = SessionLocal()
        try:
            # Query Audit Ledger for PII_DETECTION events and sum their counts from metadata
            # For simplicity, we just count the occurrences of the action
            detect_count = db.query(func.count(AuditLedger.id)).filter(
                AuditLedger.tenant_id == tenant_id,
                AuditLedger.action == "PII_DETECTION"
            ).scalar() or 0
            
            return {"tenant_id": tenant_id, "pii_incidents_total": detect_count}
        finally: db.close()
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

# --- CORE CHAT ENDPOINTS (RESTORED) ---

@app.post("/api/rag_llm", dependencies=[API_KEY_HEADER, BUDGET_GUARD])
@limiter.limit("60/minute")
async def rag_llm(request: Request, req: ChatRequest):
    try:
        from router_logic.router import get_provider_chain, invoke_with_fallback
        session_id = req.session_id or "default"
        chain = get_provider_chain(req.providers[0] if req.providers else "mistral", session_id, req.system_prompt, req.model_name, req.api_key, use_tools=req.use_tools, tenant_id=req.tenant_id, bot_id=req.bot_id, is_voice=req.is_voice, is_ephemeral=req.is_ephemeral, mfa_token=req.mfa_token)
        
        # Legal Phase: Privilege Shield Interception
        protected_context, redactions = PrivilegeShield.protect_context(req.context, req.user_role)
        if redactions:
            logger.info(f"🛡️ [PrivilegeShield] Redacted context for unauthorized role: {req.user_role}")

        # NFR-FAILOVER-001: Automatic Resilience Failover
        result = await invoke_with_fallback(
            chain,
            {"input": req.prompt, "context": protected_context},
            config={"configurable": {"session_id": session_id, "thread_id": session_id}},
            provider_chain=req.providers if req.providers else None
        )
        # Extract text from LangGraph or standard LangChain output
        if isinstance(result, dict) and "messages" in result:
            ans = result["messages"][-1].content
        elif isinstance(result, dict) and "output" in result:
            ans = result["output"]
        else: ans = str(result)
        
        # Module 4: Spoken-Style Enforcement (DSPy Upgrade)
        if req.is_voice:
            from router_logic.voice_optimizer_dspy import optimize_for_voice
            from router_logic.voice_filter import apply_voice_filter
            
            # Layer 2 (Primary): AI-Driven DSPy Optimization
            ans = await optimize_for_voice(ans, max_sentences=req.voice_max_sentences or 3)
            
            # Layer 3 (Safety): Final Regex sanitation
            ans = apply_voice_filter(ans, max_sentences=99)
            logger.info(f"[Voice] DSPy Optimizer + Sanitizer applied.")

        # Layer 4 (Healthcare Safety): Clinical Guardrail
        if req.is_voice or req.vertical == "healthcare" or req.bot_category == "medical":
            is_safe, clinical_ans, violations = await ClinicalSafetyGuardrail.check_safety(ans)
            if not is_safe:
                ans = clinical_ans
                logger.warning(f"[Safety] Clinical Safety Violation detected. Disclaimer injected. Violations: {violations}")

        # Financial Phase: Fiducial Shield Guardrail
        if req.bot_category == "financial" or req.vertical == "finance":
            is_fiducial_safe, fiducial_ans, fiducial_violations = await FiducialShield.check_safety(ans)
            if not is_fiducial_safe:
                ans = fiducial_ans
                logger.warning(f"🏦 [FiducialShield] Advice violation detected. Disclaimer injected. Violations: {fiducial_violations}")
        
        # Phase 100: Automated Quality Scoring Storage (Pillar 2)
        if isinstance(result, dict) and "groundedness" in result:
            logger.info(f"⚖️ [QUALITY] Groundedness: {result['groundedness']}, Relevance: {result['relevance']}")
            # Persist evaluation scores to the database via BFF or direct write
            # (In this demo, we emit them as headers/metadata)
            
        return {"answer": ans, "provider": req.providers[0] if req.providers else "system", "quality_scores": {"groundedness": result.get("groundedness"), "relevance": result.get("relevance")}}
    except Exception as e:
        logger.error(f"rag_llm error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)

@app.post("/api/rag_llm_stream", dependencies=[API_KEY_HEADER])
@limiter.limit("60/minute")
async def rag_llm_stream(request: Request, req: StreamRequest):
    async def event_generator():
        try:
            from router_logic.router import get_provider_chain
            session_id = req.session_id or f"stream_{int(time.time())}"
            provider = req.providers[0] if req.providers else "mistral"
            chain = get_provider_chain(provider, session_id, req.system_prompt, req.model_name, req.api_key, use_tools=req.use_tools, tenant_id=req.tenant_id, bot_id=req.bot_id, is_voice=req.is_voice, is_ephemeral=req.is_ephemeral, mfa_token=req.mfa_token)
            
            # Legal Phase: Privilege Shield Interception
            protected_context, redactions = PrivilegeShield.protect_context(req.context, req.user_role)

            async for event in chain.astream_events(
                {"input": req.prompt, "context": protected_context},
                version="v2",
                config={"configurable": {"session_id": session_id, "thread_id": session_id}}
            ):
                event_type = event["event"]
                data = event["data"]
                
                if event_type == "on_chat_model_stream":
                    chunk = data.get("chunk")
                    if chunk and hasattr(chunk, "content"):
                        chunk_text = chunk.content
                        # Module 4: For voice streaming, filter is applied by voice_bridge on complete sentences
                        # Raw chunks are passed through; sentence-level filtering happens at the BFF layer
                        yield f"data: {json.dumps({'text': chunk_text, 'provider': provider, 'is_voice': req.is_voice})}\n\n"
                
                elif event_type == "on_tool_start":
                    yield f"event: agent_action\ndata: {json.dumps({'tool': event['name'], 'status': 'busy'})}\n\n"
                    
                elif event_type == "on_chain_end" and event.get("name") == "approve":
                    # Detected Shadow Mode/HITL interrupt
                    yield f"event: metadata\ndata: {json.dumps({'shadow_mode_active': True})}\n\n"
            
            yield "event: done\ndata: \n\n"
        except Exception as e:
            logger.error(f"Stream error: {e}")
            yield f"event: error\ndata: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
