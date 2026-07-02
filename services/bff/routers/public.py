from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db
from models import Bot, Conversation, Message, Tenant, BotPromptVersion
from quotas import check_tenant_quota, record_usage
from core.limiter import limiter
from datetime import datetime
import json
import time
import re
import uuid
from utils.logger import logger
from utils.text_helpers import is_greetings_query, sanitize_html
from utils.audit import log_audit_event
from routers.voice import _get_stt_transcript, _get_ai_response, _get_tts_audio, get_voice_greeting

AI_SOURCE_RE = re.compile(r"\*\*[^*]+\(Source:\s*AI\s*Knowledge\)\*\*", re.IGNORECASE)
KB_SOURCE_RE = re.compile(r"\*\*[^*]+\(Source:\s*(?!AI\s*Knowledge)[^)]+\)\*\*", re.IGNORECASE)

def resolve_final_source(text: str, current_source: str) -> str:
    has_ai_header = bool(AI_SOURCE_RE.search(text))
    has_kb_header = bool(KB_SOURCE_RE.search(text))
    is_cached = "(cached)" in current_source
    
    if has_ai_header and (has_kb_header or "Knowledge Base" in current_source):
        return "Hybrid Source (cached)" if is_cached else "Hybrid Source"
    if has_ai_header: 
        return "AI Knowledge (cached)" if is_cached else "AI Knowledge"
    if has_kb_header: 
        return "Knowledge Base (cached)" if is_cached else "Knowledge Base"
    return current_source

router = APIRouter(prefix="/api/public", tags=["Public Widget"])

class PublicChatRequest(BaseModel):
    query: str
    session_id: str | None = None
    conversation_id: int | None = None

def verify_public_bot(request: Request, bot_id: int, db: Session) -> Bot:
    bot = db.query(Bot).filter(Bot.id == bot_id).first()
    if not bot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bot not found")
    if not bot.is_public:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bot is not public")
    
    origin = request.headers.get("origin")
    if bot.allowed_origins and origin:
        # Check against allowed origins list (e.g. ["*"] or ["https://example.com"])
        allowed = [o.strip().lower() for o in bot.allowed_origins]
        if "*" not in allowed and origin.lower() not in allowed:
            logger.warning(f"[PUBLIC] Rejected origin {origin} for bot {bot_id}")
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Origin not allowed")
            
    return bot

@router.get("/bots/{bot_id}/config")
@limiter.limit("60/minute")
async def get_bot_config(request: Request, bot_id: int, db: Session = Depends(get_db)):
    """Fetch configuration for the public chat widget initialization."""
    bot = verify_public_bot(request, bot_id, db)
    return {
        "bot_id": bot.id,
        "name": bot.name,
        "description": bot.description or "How can I help you?",
        "allowed_origins": bot.allowed_origins
    }

@router.post("/bots/{bot_id}/chat")
@limiter.limit("20/minute") # Stricter rate limit for anonymous
async def public_chat(request: Request, bot_id: int, chat_req: PublicChatRequest, db: Session = Depends(get_db)):
    """Streaming chat endpoint for the public widget."""
    bot = verify_public_bot(request, bot_id, db)
    tenant_id = bot.tenant_id
    trace_id = request.headers.get("X-Trace-ID", f"pub_{uuid.uuid4().hex[:8]}")
    
    # Check quotas
    is_allowed, quota_reason = check_tenant_quota(db, tenant_id)
    if not is_allowed:
        raise HTTPException(status_code=429, detail=f"Service unavailable: {quota_reason}")

    query = chat_req.query
    if not query:
        raise HTTPException(status_code=400, detail="Missing query")

    conversation_id = chat_req.conversation_id
    # Use widget-provided session_id, or generate a stable UUID4 for this anonymous session
    session_id = chat_req.session_id or str(uuid.uuid4())

    try:
        if not conversation_id:
            # Create anonymous conversation (user_id = None, session_id = widget visitor UUID)
            new_conv = Conversation(
                tenant_id=tenant_id, 
                user_id=None,     # Anonymous
                bot_id=bot.id, 
                session_id=str(session_id),
                title=str(query)[:50]
            )
            db.add(new_conv)
            db.commit()
            db.refresh(new_conv)
            conversation_id = new_conv.id
            
        # Log user message
        db.add(Message(conversation_id=conversation_id, role="user", content=query))
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to initialize chat")

    # Extract required attributes before entering the generator to avoid DetachedInstanceError
    bot_name = bot.name
    bot_description = bot.description
    bot_provider = bot.provider
    bot_model_name = bot.model_name
    bot_api_key = bot.api_key
    bot_prompt = bot.system_prompt
    bot_published_prompt_id = bot.published_prompt_id
    bot_tenant_bot_index = bot.tenant_bot_index

    tenant_obj = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    global_sys_prompt = tenant_obj.global_system_prompt if tenant_obj else ""

    # Pre-fetch published prompt text if applicable
    if bot_published_prompt_id:
        pub = db.query(BotPromptVersion).filter(BotPromptVersion.id == bot_published_prompt_id).first()
        if pub:
            bot_prompt = pub.prompt_text

    async def stream_generator():
        context, rag_confidence, fallback_note = "", 1.0, None
        chat_meta = {"source": "AI Knowledge"}

        # 1. RAG Retrieval
        if is_greetings_query(query):
            logger.info(f"[Public Chat] Greeting detected: '{query}'. Bypassing RAG.")
        else:
            try:
                from core.clients.rag_service import rag_service_client
                assistant_id = f"tenant_{tenant_id}_bot{bot_tenant_bot_index}"
                rag_data = await rag_service_client.query(
                    assistant=assistant_id,
                    query=query,
                    bot_name=bot_name,
                    tenant_id=tenant_id,
                    user_metadata={"role": "public", "dept": None} # Anonymous user scope
                )
                context = rag_data.get("context", "")
                results = rag_data.get("results", [])
                rag_confidence = max([r.get("score", 0) for r in results]) if results else 0.0
                
                is_hit = rag_data.get("is_cached", False)
                if context:
                    chat_meta["source"] = "Knowledge Base (cached)" if is_hit else "Knowledge Base"
                
                if rag_data.get("confidence_level") == "low":
                    logger.info(f"[Public Chat] Low confidence RAG match. Passing with unverified hint.")
                    context = f"[[UNVERIFIED SUGGESTION]]: {context}"
                    chat_meta["source"] = "Knowledge Base (unverified)"
                elif not context:
                    chat_meta["source"] = "AI Knowledge"
            except Exception as e:
                logger.error(f"[Public Chat] RAG failed: {e}")
                log_audit_event(
                    db, 
                    tenant_id=tenant_id, 
                    user_id="system", 
                    action="RAG_RETRIEVAL_ERROR", 
                    resource_type="bot", 
                    resource_id=str(bot.id), 
                    metadata={"query": query, "error": str(e), "trace_id": trace_id}
                )

        # 2. System Prompts
        # IMPORTANT: Bot persona MUST be first so LLM gives it highest priority.
        # The fallback note is intentionally NOT injected here — doing so would
        # secretly grant the LLM permission to use general knowledge, which would
        # override any domain-restriction rules set in the bot's system prompt.
        sys_prompt = f"{global_sys_prompt}\n\n{bot_prompt}" if global_sys_prompt else bot_prompt
        
        FORMATTING_INSTRUCTION = (
            "[OUTPUT FORMAT RULE]: Output ONLY pure Markdown. "
            "NEVER use any HTML tags (<br>, <b>, <i>, <p>, <span>, etc.) under any circumstance. "
            "Use **Bold Text** for all section headings to ensure UI clarity.\n\n"
        )
        SOURCE_ATTRIBUTION_INSTRUCTION = (
            "[SOURCE LABELLING RULE]: When citing facts, you MUST properly attribute sources:\n"
            "1. Append `(Source: [document_name])` IF AND ONLY IF the information is in the PROVIDED CONTEXT below. "
            "Identify the [document_name] from the 'source' attribute in the <document> tags.\n"
            "2. If multiple documents are used, list them as `(Source: doc1, doc2)`.\n"
            "3. Use `(Source: AI Knowledge)` ONLY when your primary system prompt EXPLICITLY PERMITS general-knowledge answers AND the fact is not in the context.\n"
            "4. If no relevant information is found in the context and your persona does not allow general knowledge, you MUST respond with: 'I don't have specific information on that'.\n"
            "5. DO NOT hallucinate or manufacture URLs.\n\n"
        )
        # Bot persona is FIRST for highest LLM priority. Format rules appended AFTER.
        sys_prompt = (sys_prompt or "") + "\n\n" + FORMATTING_INSTRUCTION + SOURCE_ATTRIBUTION_INSTRUCTION

        # 3. LLM Router Call
        from core.clients.llm_router import llm_router_client, ChatRequest
        from core.config import settings
        
        _chat_provider = bot_provider or settings.SYSTEM_DEFAULT_PROVIDER
        req_obj = ChatRequest(
            context=context,
            prompt=query,
            session_id=session_id,
            system_prompt=sys_prompt,
            provider=_chat_provider,
            model_name=bot_model_name or None,
            api_key=bot_api_key or None,
        )

        try:
            # Yield initial metadata for UI label sync
            yield f"event: metadata\ndata: {json.dumps({'data_source': chat_meta['source']})}\n\n"
            
            async with llm_router_client.rag_llm_stream(req_obj) as llm_resp:
                full_resp = ""
                ttft_ms = None
                total_cost = 0.0
                t_start = time.monotonic()
                is_metadata = False
                source_detected = False
                
                # Yield conversation_id immediately so frontend can bind subsequent requests
                yield f"event: conv_meta\ndata: {json.dumps({'conversation_id': conversation_id, 'session_id': session_id})}\n\n"
                
                async for line in llm_resp.aiter_lines():
                    if not line: continue
                    if line.startswith("event:"):
                        is_metadata = "metadata" in line
                        yield f"{line}\n"
                        continue
                    if line.startswith("data:"):
                        try:
                            data_json = json.loads(line[5:].strip())
                            if is_metadata:
                                total_cost = data_json.get("estimated_cost", 0.0)
                                if data_json.get("is_cached"):
                                    chat_meta["source"] = chat_meta["source"].replace(" (cached)", "") + " (cached)"
                                is_metadata = False
                            else:
                                token = data_json.get("text", "")
                                if token:
                                    clean_token = sanitize_html(token)
                                    if ttft_ms is None:
                                        ttft_ms = float(round((time.monotonic() - t_start) * 1000))
                                    full_resp += clean_token
                                    
                                    # Real-time source detection (Transition logic)
                                    if not source_detected:
                                        current_resolved = resolve_final_source(full_resp, chat_meta["source"])
                                        if current_resolved != chat_meta["source"]:
                                            source_detected = True
                                            chat_meta["source"] = current_resolved
                                            yield f"event: metadata\ndata: {json.dumps({'data_source': current_resolved})}\n\n"

                                    if clean_token != token:
                                        data_json["text"] = clean_token
                                        line = f"data: {json.dumps(data_json)}"
                        except: pass
                        yield f"{line}\n"
                    else:
                        yield f"{line}\n"
                
                # Persistence with final metadata
                if full_resp:
                    full_resp = sanitize_html(full_resp) # Ensure final sanitization
                    chat_meta["source"] = resolve_final_source(full_resp, chat_meta["source"])
                    db.add(Message(
                        conversation_id=conversation_id,
                        role="bot",
                        content=full_resp,
        rag_confidence=rag_confidence,
                        data_source=chat_meta["source"],
                        ttft_ms=ttft_ms,
                        cost=total_cost
                    ))
                    record_usage(db, tenant_id=tenant_id, bot_id=bot_id, cost=total_cost)
                    db.commit()
                    
                    # Final Metadata Push
                    yield f"event: metadata\ndata: {json.dumps({'data_source': chat_meta['source']})}\n\n"
        except Exception as e:
            logger.error(f"[Public Chat] Stream failed: {e}")
            yield f"event: error\ndata: {json.dumps({'detail': str(e)})}\n\n"
            
    return StreamingResponse(stream_generator(), media_type="text/event-stream")

# --- Public Voice Endpoints ---

@router.post("/bots/{bot_id}/voice")
@limiter.limit("5/minute") # Strict limit for voice (cost-intensive)
async def public_voice(
    request: Request,
    bot_id: int,
    audio: UploadFile = File(...),
    session_id: str | None = Form(None),
    conversation_id: int | None = Form(None),
    db: Session = Depends(get_db)
):
    """Anonymous Voice Orchestrator for the public widget."""
    bot = verify_public_bot(request, bot_id, db)
    tenant_id = bot.tenant_id
    
    # Check quotas
    is_allowed, quota_reason = check_tenant_quota(db, tenant_id)
    if not is_allowed:
        raise HTTPException(status_code=429, detail=f"Service unavailable: {quota_reason}")

    u_hex = uuid.uuid4().hex
    trace_id = f"pub_voice_{u_hex[:8]}"
    session_id = session_id or str(uuid.uuid4())

    # Extract required attributes if needed (already fetched 'bot' in verify_public_bot)
    bot_name = bot.name
    tenant_id = bot.tenant_id

    # 1. Transcribe (Reusable from voice.py logic, but for public)
    from routers.voice import _get_stt_transcript, _get_ai_response, _get_tts_audio
    
    try:
        stt_result = await _get_stt_transcript(audio, bot, trace_id)
        user_text = stt_result.get("text", "").strip()
        
        if not user_text:
            return {
                "user_text": "",
                "ai_text": "I didn't catch that. Please try again.",
                "audio": None,
                "conversation_id": conversation_id
            }

        # 2. Persistence (Create conv if new)
        if not conversation_id:
            new_conv = Conversation(
                tenant_id=tenant_id, 
                user_id=None, 
                bot_id=bot.id, 
                session_id=session_id,
                title=user_text[:50]
            )
            db.add(new_conv); db.commit(); db.refresh(new_conv)
            conversation_id = new_conv.id
        
        db.add(Message(conversation_id=conversation_id, role="user", content=user_text))
        db.commit()

        # 3. Respond
        # Note: We use user_id=0 or None internally for the voice helper
        ai_result = await _get_ai_response(
            user_text, 
            bot, 
            tenant_id, 
            0, # user_id for anonymous
            trace_id, 
            db,
            session_id=session_id
        )
        ai_text = ai_result["ai_text"]
        
        # 4. Synthesize
        audio_b64 = await _get_tts_audio(ai_text, trace_id)
        
        # 5. Persist Bot Reply
        db.add(Message(
            conversation_id=conversation_id, 
            role="bot", 
            content=ai_text,
            rag_confidence=ai_result["rag_confidence"],
            data_source=ai_result["data_source"]
        ))
        db.commit()
        
        # Log Usage
        record_usage(db, tenant_id, amount=ai_result.get("cost", 0.0), bot_id=bot.id)

        return {
            "user_text": user_text,
            "ai_text": ai_text,
            "audio": audio_b64,
            "conversation_id": conversation_id,
            "session_id": session_id,
            "source": ai_result["data_source"]
        }

    except Exception as e:
        logger.error(f"[Public Voice] Error: {e}")
        raise HTTPException(status_code=500, detail="Voice processing failed")
