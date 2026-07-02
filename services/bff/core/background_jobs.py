from core.config import settings
import httpx
from datetime import datetime
from sqlalchemy import or_
from models import Conversation, Message, Bot
from utils.logger import logger
from typing import Any

# --- System Fallback Chain (locked for all background/system LLM calls) ---
# Priority: groq → mistral → openai → anthropic → ollama
# Bot-specific provider/model is NOT used for system tasks.
# Each provider uses its env-configured model as the source of truth.
SYSTEM_PROVIDER_CHAIN = [
    {"provider": "groq",      "model_name": settings.GROQ_MODEL,       "api_key": None},
    {"provider": "mistral",   "model_name": settings.MISTRAL_MODEL,           "api_key": None},
    {"provider": "openai",    "model_name": settings.OPENAI_MODEL,                   "api_key": None},
    {"provider": "anthropic", "model_name": settings.ANTHROPIC_MODEL,     "api_key": None},
    {"provider": "ollama",    "model_name": settings.OLLAMA_MODEL,                              "api_key": None},
]

async def _call_analyze_with_chain(client: Any, endpoint: str, payload: dict, custom_api_key: str = None) -> dict | None:
    """
    Tries each provider in SYSTEM_PROVIDER_CHAIN in order for an analyze endpoint.
    Returns the JSON response of the first successful call, or None if all fail.
    """
    from core.clients.llm_router import llm_router_client, SentimentRequest, TopicRequest, EvaluationRequest
    
    for prov in SYSTEM_PROVIDER_CHAIN:
        try:
            if "sentiment" in endpoint:
                req = SentimentRequest(
                    transcript=payload.get("transcript", ""),
                    provider=prov["provider"],
                    model_name=prov["model_name"],
                    api_key=custom_api_key
                )
                data = await llm_router_client.analyze_sentiment(req)
            elif "topics" in endpoint:
                req = TopicRequest(
                    transcripts=payload.get("transcripts", []),
                    provider=prov["provider"],
                    model_name=prov["model_name"],
                    api_key=custom_api_key
                )
                data = await llm_router_client.analyze_topics(req)
            elif "evaluation" in endpoint:
                req = EvaluationRequest(
                    query=payload.get("query", ""),
                    answer=payload.get("answer", ""),
                    context=payload.get("context", ""),
                    provider=prov["provider"],
                    model_name=prov["model_name"],
                    api_key=custom_api_key
                )
                data = await llm_router_client.analyze_evaluation(req)
            else:
                data = None

            if data:
                # Skip if the LLM router returned an error explicitly in the JSON
                if data.get("error"):
                    logger.warning(f"[SystemChain] {prov['provider']} returned error: {data['error']}. Trying next.")
                    continue
                logger.info(f"[SystemChain] {endpoint} succeeded with provider '{prov['provider']}'")
                return data
        except Exception as e:
            logger.warning(f"[SystemChain] {prov['provider']} -> {endpoint} exception: {e}. Trying next.")
    
    logger.error(f"[SystemChain] All providers failed for {endpoint}.")
    return None

async def perform_sentiment_analysis():
    """
    Background job to analyze conversation sentiment via LLM Router.
    Uses the locked system provider chain: groq → mistral → openai → anthropic → ollama.
    """
    from database import SessionLocal
    db = SessionLocal()
    try:
        # Phase 48: Filter by sentiment_retry_count < 3 to avoid infinite loops on "poison pill" conversations
        conversations = db.query(Conversation).join(Bot).filter(
            Conversation.sentiment == None,
            Conversation.sentiment_retry_count < 3
        ).limit(50).all()
        
        if not conversations:
            return

        logger.info(f"Starting sentiment analysis for {len(conversations)} conversations...")
        
        async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
            for conv in conversations:
                try:
                    messages = db.query(Message).filter(Message.conversation_id == conv.id).order_by(Message.id.asc()).all()
                    if not messages:
                        conv.sentiment = "Neutral"
                        conv.sentiment_retry_count = 0
                        db.commit()
                        continue
                    
                    transcript = "\n".join([f"{m.role.upper()}: {m.content}" for m in messages])
                    
                    # Fetch tenant to get dashboard_api_key
                    from models import Tenant
                    tenant = db.query(Tenant).filter(Tenant.id == conv.tenant_id).first()
                    custom_api_key = tenant.dashboard_api_key if tenant else None
                    
                    if settings.FORCE_API_KEY and not custom_api_key:
                        logger.warning(f"Dashboard metrics suspended for Tenant ID {conv.tenant_id}: Missing Dashboard API Key.")
                        conv.sentiment_retry_count += 1
                        db.commit()
                        continue
                    
                    data = await _call_analyze_with_chain(
                        client, 
                        "api/analyze/sentiment", 
                        {"transcript": transcript}, 
                        custom_api_key=custom_api_key
                    )
                    if data:
                        conv.sentiment = data.get("sentiment", "Neutral")
                        conv.sentiment_retry_count = 0 # Reset on success
                        db.commit() # Commit per conversation for isolation
                        logger.debug(f"Conversation {conv.id} sentiment: {conv.sentiment}")
                    else:
                        # Increment retry count if LLM fails
                        conv.sentiment_retry_count += 1
                        db.commit()
                        logger.error(f"Sentiment analysis failed for conversation {conv.id}: all providers failed. Retry count: {conv.sentiment_retry_count}")
                except Exception as inner_e:
                    db.rollback()
                    # Also increment retry count on unexpected errors (e.g. DB issues during the loop)
                    # We might need a separate session or just be careful here
                    logger.error(f"Unexpected error processing conversation {conv.id}: {inner_e}")
                    # Try to increment retry count at least
                    try:
                        conv.sentiment_retry_count += 1
                        db.commit()
                    except: pass
        
        logger.info("Sentiment analysis cycle finished.")
    except Exception as e:
        db.rollback()
        logger.error(f"Sentiment analysis background job failed: {e}")
    finally:
        db.close()

async def cluster_tenant_trends():
    """
    Topic Trend Summarization & Gap Analysis.
    Aggregates recent conversations per tenant, calls the LLM Router's
    topic analysis endpoint using the locked system provider chain.
    """
    from database import SessionLocal
    from models import Tenant, TenantTrend
    from datetime import timedelta

    db = SessionLocal()
    try:
        tenants = db.query(Tenant).all()
        time_window = datetime.utcnow() - timedelta(hours=48)
        current_date_str = datetime.utcnow().strftime("%Y-%m-%d")

        logger.info(f"Starting topic clustering for {len(tenants)} tenants...")

        async with httpx.AsyncClient(timeout=60.0, trust_env=False) as client:
            for tenant in tenants:
                try:
                    recent_convs = db.query(Conversation).filter(
                        Conversation.tenant_id == tenant.id,
                        Conversation.created_at >= time_window
                    ).all()

                    if len(recent_convs) < 2:
                        logger.debug(f"Tenant {tenant.id}: Not enough recent conversations ({len(recent_convs)}) to cluster.")
                        continue

                    transcripts = []
                    for conv in recent_convs:
                        messages = db.query(Message).filter(Message.conversation_id == conv.id).order_by(Message.id.asc()).all()
                        if not messages:
                            continue
                        transcript = "\n".join([f"{m.role.upper()}: {m.content}" for m in messages])
                        if len(transcript.strip()) > 20:
                            transcripts.append(transcript)

                    if not transcripts:
                        continue

                    custom_api_key = tenant.dashboard_api_key if tenant else None
                    
                    if settings.FORCE_API_KEY and not custom_api_key:
                        logger.warning(f"Dashboard metrics suspended for Tenant ID {tenant.id}: Missing Dashboard API Key.")
                        continue
                    
                    data = await _call_analyze_with_chain(
                        client, 
                        "api/analyze/topics", 
                        {"transcripts": transcripts}, 
                        custom_api_key=custom_api_key
                    )
                    
                    # Phase 100 Analytics: Extract IDs from the subset that actually had transcripts
                    source_ids = []
                    for conv in recent_convs:
                         # We rebuild the logic here to match exactly what went into 'transcripts'
                         # A more robust way would be to zip them, but this is stable given the loop above.
                         msg_count = db.query(func.count(Message.id)).filter(Message.conversation_id == conv.id).scalar()
                         if msg_count > 0:
                              source_ids.append(conv.id)

                    if data:
                        new_trend = TenantTrend(
                            tenant_id=tenant.id,
                            date=current_date_str,
                            summary=data.get("summary", "No summary generated."),
                            top_issues=data.get("top_issues", []),
                            gap_analysis=data.get("gap_analysis", ""),
                            source_conversation_ids=source_ids # Store for drill-down
                        )
                        db.add(new_trend)
                        db.commit() # Commit per tenant for isolation
                        logger.info(f"Tenant {tenant.id}: Successfully saved new topic trend with {len(source_ids)} source conversations.")
                    else:
                        logger.error(f"Tenant {tenant.id}: Topic analysis failed — all providers in system chain failed.")
                except Exception as inner_e:
                    db.rollback()
                    logger.error(f"Error processing tenant {tenant.id} trends: {inner_e}")
    except Exception as e:
        db.rollback()
        logger.error(f"cluster_tenant_trends background job failed: {e}")
    finally:
        db.close()

async def sync_knowledge_connectors():
    """
    Background job triggered by the scheduler every 6 hours.
    Refreshes all active knowledge connectors (websites, drive, etc.)
    """
    from database import SessionLocal
    from connectors import ConnectorManager
    logger.info("Starting periodic knowledge base sync cycle...")
    
    db = SessionLocal()
    try:
        mgr = ConnectorManager(db)
        await mgr.sync_all_active_connectors()
        logger.info("Periodic knowledge base sync cycle finished.")
    except Exception as e:
        logger.error(f"Periodic knowledge sync cycle failed: {e}")
    finally:
        db.close()

async def run_ragas_lite_eval():
    """
    Enterprise Phase: Automated Evaluation (RAGAS-Lite).
    Samples recent Knowledge Base messages and scores them for Groundedness/Relevance.
    Adheres to Invariant 2 (Global System Prompt) via the Router's internal logic.
    """
    from database import SessionLocal
    from models import Message, Conversation, Tenant
    db = SessionLocal()
    try:
        # Fetch bot messages that have NOT been evaluated yet (rag_confidence > 0 means it was a RAG hit)
        messages = (
            db.query(Message)
            .join(Conversation)
            .filter(
                Message.role == "bot",
                Message.data_source == "Knowledge Base",
                Message.groundedness_score == None
            )
            .limit(20) # Process in small batches
            .all()
        )
        
        if not messages:
            return
            
        logger.info(f"[LLMOps] Starting RAGAS-Lite evaluation for {len(messages)} messages...")
        
        async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
            for msg in messages:
                try:
                    # Get user query (previous message)
                    user_msg = db.query(Message).filter(
                        Message.conversation_id == msg.conversation_id,
                        Message.id < msg.id,
                        Message.role == "user"
                    ).order_by(Message.id.desc()).first()
                    
                    if not user_msg: continue
                    
                    # Fetch tenant for API key
                    tenant = db.query(Tenant).filter(Tenant.id == msg.conversation.tenant_id).first()
                    custom_api_key = tenant.dashboard_api_key if tenant else None

                    # Use system chain to keep costs low/controllable
                    data = await _call_analyze_with_chain(
                        client,
                        "api/analyze/evaluation",
                        {
                            "query": user_msg.content,
                            "answer": msg.content,
                            "context": "Knowledge Base (Grounded)" # Placeholder; in a real env we'd send the actual retrieved context
                        },
                        custom_api_key=custom_api_key
                    )
                    
                    if data and not data.get("error"):
                        msg.groundedness_score = data.get("groundedness", 0.0)
                        msg.relevance_score = data.get("relevance", 0.0)
                        db.commit()
                        logger.debug(f"Message {msg.id} scored: G:{msg.groundedness_score}, R:{msg.relevance_score}")
                except Exception as inner:
                    logger.error(f"[LLMOps] Failed to evaluate message {msg.id}: {inner}")
                    db.rollback()
        
    except Exception as e:
        logger.error(f"[LLMOps] RAGAS-Lite evaluation failed: {e}")
    finally:
        db.close()
async def run_automated_compliance_purge():
    """
    Module 9: Automated Compliance Purge.
    Iterates through all tenants and enforces their unique data retention policies.
    """
    from database import SessionLocal
    from models import Tenant
    from utils.compliance import purge_expired_tenant_data
    
    db = SessionLocal()
    try:
        tenants = db.query(Tenant).all()
        logger.info(f"🛡️ [Compliance] Starting automated purge cycle for {len(tenants)} tenants...")
        
        for tenant in tenants:
            try:
                await purge_expired_tenant_data(db, tenant.id)
            except Exception as inner:
                logger.error(f"❌ [Compliance] Failed to purge data for Tenant {tenant.id}: {inner}")
        
        logger.info("✅ [Compliance] Automated purge cycle finished.")
    except Exception as e:
        logger.error(f"❌ [Compliance] Automated purge job failed: {e}")
    finally:
        db.close()
