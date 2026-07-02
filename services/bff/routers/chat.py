from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from core.config import settings
from sqlalchemy.orm import Session
from database import get_db
from models import Message, Conversation, Bot, User, UserFeedback, Tenant, BotPromptVersion, ToolApproval
from quotas import check_tenant_quota, record_usage
from core.security import get_current_user, get_current_key_or_user
from core.limiter import limiter
from datetime import datetime
from utils.audit import log_audit_event
from core.audit import AuditManager
from utils.events import dispatch_agent_event
from utils.logger import logger
from utils.text_helpers import is_greetings_query, sanitize_html, post_process_llm_response
from utils.pii_masking import mask_sensitive_data
from utils.evaluation import start_background_evaluation
import json
import time
import re
import os
import asyncio

# Pre-compiled Regex patterns for performance and stability
AI_SOURCE_RE = re.compile(r"\*\*[^*]+\(Source:\s*AI\s*Knowledge\)\*\*", re.IGNORECASE)
# KB Source: Matches (Source: something) where something is NOT AI Knowledge
KB_SOURCE_RE = re.compile(r"\*\*[^*]+\(Source:\s*(?!AI\s*Knowledge)[^)]+\)\*\*", re.IGNORECASE)

router = APIRouter(prefix="/api", tags=["Chat"])

RAG_SERVICE_URL = settings.RAG_SERVICE_URL
LLM_ROUTER_URL = settings.LLM_ROUTER_URL
RAG_API_KEY = settings.RAG_API_KEY
LLM_ROUTER_API_KEY = settings.LLM_ROUTER_API_KEY

# --- Helpers ---

SMALL_TALK_PATTERNS = [
    r"^(hi|hello|hey|greetings|howdy|hola|bonjour|yo|sup)(\s+|[!?.]|$)",
    r"^how are you(\s+|[!?.]|$)",
    r"^what's up(\s+|[!?.]|$)",
    r"^(thanks|thank you|thx|cheers)(\s+|[!?.]|$)",
    r"^who (are|is) (you|this)(\s+|[!?.]|$)",
    r"^what (can you|do you) do(\s+|[!?.]|$)",
    r"^good (morning|afternoon|evening|night)(\s+|[!?.]|$)",
    r"^(bye|goodbye|see you|later|gn)(\s+|[!?.]|$)"
]

# --- Schemas ---

class MessageCreate(BaseModel):
    role: str
    content: str

class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    role: str
    content: str
    data_source: Optional[str] = None
    created_at: datetime
    class Config: from_attributes = True

class ConversationCreate(BaseModel):
    bot_id: int
    title: Optional[str] = None

class UserFeedbackCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None

class UserFeedbackResponse(BaseModel):
    rating: int
    comment: Optional[str]
    created_at: datetime
    class Config: from_attributes = True

class ConversationUpdate(BaseModel):
    title: str
    
class ConversationResponse(BaseModel):
    id: int
    tenant_id: int
    user_id: Optional[int] = None
    bot_id: int
    bot_name: Optional[str] = None
    title: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    messages: List[MessageResponse] = []
    user_feedback: Optional[UserFeedbackResponse] = None
    
    @field_validator("user_feedback", mode="before")
    @classmethod
    def validate_user_feedback(cls, v):
        if isinstance(v, list): return v[0] if v else None
        return v
    class Config: from_attributes = True

# --- Endpoints ---

@router.get("/users/search")
async def search_users(
    q: str = "",
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Search users within the same tenant by name or email (global /api/users/search path)."""
    tenant_id = current_user["tenant_id"]
    query = db.query(User).filter(User.tenant_id == tenant_id)
    if q:
        like = f"%{q}%"
        query = query.filter((User.name.ilike(like)) | (User.email.ilike(like)))
    return query.limit(20).all()

@router.post("/conversations", response_model=ConversationResponse)
async def create_conversation(conversation: ConversationCreate, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    initial_title = conversation.title or "New Conversation"
    
    # A/B Testing Logic (Phase 105)
    prompt_version_id = None
    bot_obj = db.query(Bot).filter(Bot.id == conversation.bot_id).first()
    if bot_obj and bot_obj.ab_test_enabled:
        import random
        # Choose between Variant A and Variant B based on split
        if random.random() < bot_obj.variant_split:
            prompt_version_id = bot_obj.variant_a_id
        else:
            prompt_version_id = bot_obj.variant_b_id
            
    db_conversation = Conversation(
        tenant_id=current_user.get("tenant_id"), 
        user_id=current_user.get("user_id"), 
        bot_id=conversation.bot_id, 
        title=initial_title,
        prompt_version_id=prompt_version_id
    )
    db.add(db_conversation); db.commit(); db.refresh(db_conversation)
    return db_conversation

@router.get("/conversations", response_model=List[ConversationResponse])
async def list_conversations(
    bot_id: Optional[int] = None, 
    limit: int = 50,
    current_user: dict = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    """List recent conversations for the current user/tenant with pagination to prevent UI hangs."""
    tenant_id, user_id, role = current_user.get("tenant_id"), current_user.get("user_id"), current_user.get("role")
    query = db.query(Conversation).filter(Conversation.tenant_id == tenant_id)
    if role not in ["admin", "super_admin"]: 
        query = query.filter(Conversation.user_id == user_id)
    if bot_id: 
        query = query.filter(Conversation.bot_id == bot_id)
    
    # Phase 24 Scalability: Limit to 50 recent to ensure instant sidebar loading
    conversations = query.order_by(Conversation.updated_at.desc()).limit(limit).all()
    
    if not conversations:
        return []

    # Enrichment: Bulk fetch bot names to avoid N+1 queries
    bot_ids = list(set(c.bot_id for c in conversations if c.bot_id))
    bot_names = {b.id: b.name for b in db.query(Bot.id, Bot.name).filter(Bot.id.in_(bot_ids)).all()}
            
    for c in conversations:
        setattr(c, 'bot_name', bot_names.get(c.bot_id, "Assistant"))
        # Phase 24 Scalability: Ensure all fields expected by ConversationResponse are populated
        if not hasattr(c, 'messages'): setattr(c, 'messages', [])
        if not hasattr(c, 'user_feedback'): setattr(c, 'user_feedback', None)
            
    return conversations

@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete a conversation and all its messages."""
    user_id, role = current_user.get("user_id"), current_user.get("role")
    
    # Authorization check
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    if "admin" not in role and conv.user_id != user_id:
        raise HTTPException(status_code=403, detail="Permission denied")
        
    try:
        # Delete related messages and feedback first (if not handled by cascade)
        db.query(Message).filter(Message.conversation_id == conversation_id).delete()
        db.query(UserFeedback).filter(UserFeedback.conversation_id == conversation_id).delete()
        
        # Delete conversation
        db.delete(conv)
        db.commit()
        return {"status": "ok", "message": "Conversation deleted successfully"}
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting conversation {conversation_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.patch("/conversations/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(conversation_id: int, update_data: ConversationUpdate, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update conversation title."""
    user_id, role = current_user.get("user_id"), current_user.get("role")
    
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    if "admin" not in role and conv.user_id != user_id:
        raise HTTPException(status_code=403, detail="Permission denied")
        
    conv.title = update_data.title
    db.commit()
    db.refresh(conv)
    
    # Enrichment
    bot_name = "Assistant"
    bot_obj = db.query(Bot).filter(Bot.id == conv.bot_id).first()
    if bot_obj: bot_name = bot_obj.name
    
    return {**conv.__dict__, "messages": [], "user_feedback": None, "bot_name": bot_name}

@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(conversation_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    tenant_id, user_id, role = current_user.get("tenant_id"), current_user.get("user_id"), current_user.get("role")
    query = db.query(Conversation).filter(Conversation.id == conversation_id)
    if "admin" not in role: query = query.filter(Conversation.user_id == user_id)
    else: query = query.filter(Conversation.tenant_id == tenant_id)
    conversation = query.first()
    if not conversation: raise HTTPException(status_code=404, detail="Conversation not found")
    
    feedback = db.query(UserFeedback).filter(UserFeedback.conversation_id == conversation_id).first()
    sorted_messages = sorted(conversation.messages, key=lambda m: m.id)[-100:]
    
    # Include bot name
    bot_name = "Assistant"
    bot_obj = db.query(Bot).filter(Bot.id == conversation.bot_id).first()
    if bot_obj: bot_name = bot_obj.name
    
    return {**conversation.__dict__, "messages": sorted_messages, "user_feedback": feedback, "bot_name": bot_name}

@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageResponse])
async def get_conversation_messages(conversation_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return all messages for a specific conversation (frontend history)."""
    # Authorization check
    user_id, role = current_user.get("user_id"), current_user.get("role")
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv: raise HTTPException(status_code=404, detail="Conversation not found")
    if "admin" not in role and conv.user_id != user_id:
        raise HTTPException(status_code=403, detail="Permission denied")
    
    messages = db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.id.asc()).all()
    return messages

@router.post("/conversations/{conversation_id}/messages", response_model=MessageResponse)
async def save_conversation_message(conversation_id: int, msg: MessageCreate, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Manually persist a message to the database (frontend saveMessage)."""
    # Authorization check
    user_id, role = current_user.get("user_id"), current_user.get("role")
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv: raise HTTPException(status_code=404, detail="Conversation not found")
    if "admin" not in role and conv.user_id != user_id:
        raise HTTPException(status_code=403, detail="Permission denied")
    
    db_msg = Message(conversation_id=conversation_id, role=msg.role, content=msg.content)
    db.add(db_msg)
    
    # Auto-title if currently empty or generic
    is_generic = not conv.title or conv.title.lower() == "untitled conversation" or conv.title == "New Conversation" or conv.title.startswith("Conversation ")
    if msg.role == "user" and is_generic:
        conv.title = msg.content[:50] + ("..." if len(msg.content) > 50 else "")
    
    # Update bot activity (FR-BOT-005)
    if conv.bot_id:
        db.query(Bot).filter(Bot.id == conv.bot_id).update({"last_activity": datetime.utcnow()})
    
    db.commit(); db.refresh(db_msg)
    return db_msg

@router.post("/conversations/{conversation_id}/feedback")
async def submit_conversation_feedback(conversation_id: int, feedback: UserFeedbackCreate, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Submit user rating and comment for a conversation."""
    # Authorization check
    user_id, role = current_user.get("user_id"), current_user.get("role")
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv: raise HTTPException(status_code=404, detail="Conversation not found")
    if role not in ["admin", "super_admin"] and conv.user_id != user_id:
        raise HTTPException(status_code=403, detail="Permission denied")
    
    # Check if feedback already exists, update if so, else create
    db_feedback = db.query(UserFeedback).filter(UserFeedback.conversation_id == conversation_id).first()
    if db_feedback:
        db_feedback.rating = feedback.rating
        db_feedback.comment = feedback.comment
        db_feedback.created_at = datetime.utcnow()
    else:
        db_feedback = UserFeedback(
            conversation_id=conversation_id,
            user_id=user_id,
            rating=feedback.rating,
            comment=feedback.comment
        )
        db.add(db_feedback)
    
    db.commit()
    return {"status": "ok"}

# --- RAG + LLM Orchestration ---

@router.post("/rag_llm")
@limiter.limit("30/minute")
async def rag_llm(request: Request, current_user: dict = Depends(get_current_key_or_user), db: Session = Depends(get_db)):
    # Phase 24 Invariant: Always extract or generate Trace-ID
    trace_id = request.headers.get("X-Trace-ID", f"chat_{os.urandom(4).hex()}")
    data = await request.json()
    query, tenant_id = data.get("query"), current_user.get("tenant_id")
    is_allowed, quota_reason = check_tenant_quota(db, tenant_id)
    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Quota exceeded: {quota_reason}"
        )

    bot_id, conversation_id = data.get("bot_id"), data.get("conversation_id")
    
    # Phase 24: Security Isolation Check (FR-AUTH-015)
    # Ensure bot belongs to tenant
    if bot_id:
        bot_obj = db.query(Bot).filter(Bot.id == bot_id).first()
        if not bot_obj:
            raise HTTPException(status_code=404, detail="Bot not found")
        if bot_obj.tenant_id != tenant_id:
            logger.warning(f"[SECURITY] Tenant {tenant_id} attempted unauthorized access to Bot {bot_id}")
            raise HTTPException(status_code=403, detail="Unauthorized: Bot belongs to another tenant")
        
        bot_index, bot_name = bot_obj.tenant_bot_index, bot_obj.name
        bot_obj.last_activity = datetime.utcnow() # Update bot activity (FR-BOT-005)
    else:
        bot_name = data.get("bot_name", "Assistant")
        bot_index = None

    # Ensure conversation belongs to tenant/user
    if conversation_id:
        existing_conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if not existing_conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        if existing_conv.tenant_id != tenant_id or (current_user.get("role") != "admin" and existing_conv.user_id != current_user.get("user_id")):
            raise HTTPException(status_code=403, detail="Unauthorized conversation access")
    
    session_id = data.get("session_id") or f"user_{current_user.get('user_id', 'default')}_bot_{bot_id or 'default'}"
    if not query: return {"error": "Missing query"}
    
    # HIPAA Compliance: Scour user input for PII before persistence or LLM ingestion
    masked_query = mask_sensitive_data(query)
    
    # Pillar 4: Shadow Mode Guard (Phase 7)
    # Block new turns if an action is awaiting authorization
    if conversation_id:
        pending = db.query(ToolApproval).filter(
            ToolApproval.conversation_id == conversation_id,
            ToolApproval.status == "pending"
        ).first()
        if pending:
            return {
                "error": "action_pending_approval",
                "message": f"Your request to use '{pending.tool_name}' is currently awaiting administrator authorization.",
                "approval_id": pending.id
            }

    try:
        if not conversation_id:
            new_conv = Conversation(tenant_id=tenant_id, user_id=current_user.get("user_id"), bot_id=bot_id or (bot_obj.id if bot_id else 1), title=masked_query[:50])
            db.add(new_conv); db.commit(); db.refresh(new_conv); conversation_id = new_conv.id
        db.add(Message(conversation_id=conversation_id, role="user", content=masked_query))
        db.commit()
    except Exception as e: 
        db.rollback()
        return {"error": str(e)}

    # Initialization
    full_resp, ttft_ms = "", None
    context_chunks, rag_confidence, fallback_note = [], 1.0, None
    chat_meta = {"source": "AI Knowledge", "reasoning": ""} 
    
    # Phase 16: Simplified Agentic Gateway
    # Instead of manual RAG orchestration, we set use_tools=True 
    # and let the Agentic LLM Router handle reasoning and action.
    
    # 2. Add Missing Tenant Object for Global System Prompts
    tenant_obj = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    
    # 3. Build System Prompt with Bot Persona Priority
    p_bot = bot_obj.system_prompt
    conv_obj = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if conv_obj and conv_obj.prompt_version_id:
        variant = db.query(BotPromptVersion).filter(BotPromptVersion.id == conv_obj.prompt_version_id).first()
        if variant: p_bot = variant.prompt_text
    elif bot_obj.published_prompt_id:
        pub = db.query(BotPromptVersion).filter(BotPromptVersion.id == bot_obj.published_prompt_id).first()
        if pub: p_bot = pub.prompt_text
    
    p_final = f"{tenant_obj.global_system_prompt}\n\n{p_bot}" if (tenant_obj and tenant_obj.global_system_prompt) else p_bot
    sys_prompt = p_final
    
    # Static Formatting and Attribution Rules
    FORMATTING_INSTRUCTION = (
        "[OUTPUT FORMAT RULE]: Output ONLY pure Markdown. "
        "NEVER use any HTML tags. Use **Bold Text** for all section headings.\n\n"
    )
    SOURCE_ATTRIBUTION_INSTRUCTION = (
        "[SOURCE LABELLING RULE]: When citing facts from your internal knowledge base tool:\n"
        "1. Append `(Source: [document_name])` if provided in the tool output.\n"
        "2. Use `(Source: AI Knowledge)` for general reasoning.\n\n"
    )
    
    sys_prompt = FORMATTING_INSTRUCTION + SOURCE_ATTRIBUTION_INSTRUCTION + (sys_prompt or "")

    _chat_provider = (bot_obj.provider if bot_id and bot_obj else None) or settings.SYSTEM_DEFAULT_PROVIDER
    _bot_model = bot_obj.model_name if (bot_id and bot_obj) else None
    _chat_api_key = (bot_obj.api_key if (bot_id and bot_obj) else None) or None

    from core.clients.llm_router import llm_router_client, ChatRequest
    
    req_obj = ChatRequest(
        context="", # Offloaded to tools
        session_id=session_id,
        system_prompt=sys_prompt,
        provider=_chat_provider,
        model_name=_bot_model,
        api_key=_chat_api_key,
        tenant_id=str(tenant_id),
        bot_id=bot_id,
        use_tools=True, # THE AGENTIC SWITCH
        is_voice=data.get("is_voice", False),
        voice_max_sentences=data.get("voice_max_sentences", bot_obj.voice_max_sentences if bot_obj else 3),
        bot_category=bot_obj.category if bot_obj else "general",
        vertical=bot_obj.vertical if bot_obj else "general",
        is_ephemeral=data.get("is_ephemeral", False),
        user_role=current_user.get("role", "user"),
        mfa_token=data.get("mfa_token"),
        prompt=masked_query # Pass masked version to the LLM
    )
    
    def resolve_final_source(text: str, current_source: str) -> str:
        """Helper to determine the most accurate source label based on regex-detected headers."""
        has_ai_header = bool(AI_SOURCE_RE.search(text))
        has_kb_header = bool(KB_SOURCE_RE.search(text))
        is_cached = "(cached)" in current_source
        
        # Priority 1: Knowledge Base (High Stickiness)
        if has_kb_header or "Knowledge Base" in current_source:
            # If the response has AI header too, it's hybrid
            if has_ai_header: 
                return "Hybrid Source (cached)" if is_cached else "Hybrid Source"
            return "Knowledge Base (cached)" if is_cached else "Knowledge Base"
        
        # Priority 2: AI Knowledge
        if has_ai_header:
            return "AI Knowledge (cached)" if is_cached else "AI Knowledge"
        
        return current_source

    async def stream_generator():
        try:
            nonlocal full_resp, ttft_ms, chat_meta
            # Phase 632: Immediate initial metadata yield for UI label sync
            yield f"event: metadata\ndata: {json.dumps({'data_source': chat_meta['source']})}\n\n"
            
            async with llm_router_client.rag_llm_stream(req_obj, trace_id=trace_id) as llm_resp:
                total_cost = 0.0
                t_start = time.monotonic()
                is_metadata = False
                source_detected = False
                
                async for line in llm_resp.aiter_lines():
                    if not line: continue
                    
                    if line.startswith("event:"):
                        is_metadata = "metadata" in line
                        yield f"{line}\n"
                        continue
                    
                    if line.startswith("data:"):
                        try:
                            data_stripped = line[5:].strip()
                            if not data_stripped: continue
                            data_json = json.loads(data_stripped)
                            
                            if is_metadata:
                                total_cost = data_json.get("estimated_cost", 0.0)
                                if data_json.get("is_cached"):
                                    chat_meta["source"] = chat_meta["source"].replace(" (cached)", "") + " (cached)"
                                is_metadata = False
                            else:
                                e_type = data_json.get("type", "text")
                                
                                # 1. Thought / Streaming Text
                                if e_type == "text":
                                    token = data_json.get("content", "")
                                    if token:
                                        clean_token = sanitize_html(token)
                                        if ttft_ms is None:
                                            ttft_ms = round((time.monotonic() - t_start) * 1000, 1)
                                        full_resp += clean_token
                                        
                                        # Phase 631: Enhanced Real-time source detection (Transition logic)
                                        if not source_detected:
                                            current_resolved = resolve_final_source(full_resp, chat_meta["source"])
                                            if current_resolved != chat_meta["source"]:
                                                source_detected = True
                                                chat_meta["source"] = current_resolved
                                                yield f"event: metadata\ndata: {json.dumps({'data_source': current_resolved})}\n\n"
                                        
                                        yield f"data: {json.dumps({'text': clean_token})}\n\n"
                                
                                # 2. Reasoning Capture (Explainable AI / CoT)
                                elif e_type == "thought" or e_type == "reasoning":
                                    thought_chunk = data_json.get("content", "")
                                    chat_meta["reasoning"] += thought_chunk
                                    # Forward to frontend for "Thinking..." UI states if desired
                                    yield f"event: thought\ndata: {json.dumps({'thought': thought_chunk})}\n\n"

                                # 3. Tool Telemetry (Intelligence Hub)
                                elif e_type == "tool_start":
                                    tool_name = data_json.get("tool")
                                    logger.info(f"🛠️ [Intelligence Hub] Bot {bot_id} started tool: {tool_name}")
                                    yield f"event: tool_start\ndata: {json.dumps({'tool': tool_name})}\n\n"

                                # 3. Shadow Mode (HITL Interrupt)
                                    
                                    yield f"event: shadow_mode\ndata: {json.dumps({'tool': tool_name, 'approval_id': new_approval.id})}\n\n"
                                
                                # 4. Context Capture for Evaluation
                                elif e_type == "context_chunk":
                                    chunk_text = data_json.get("content", "")
                                    if chunk_text: context_chunks.append(chunk_text)
                        except Exception as e: 
                            logger.debug(f"[Chat] Non-fatal chunk processing error: {e}")
                        yield f"{line}\n"
                
                if full_resp:
                    full_resp = post_process_llm_response(full_resp)
                    
                    # Medical disclaimer guardrail (Task 5)
                    is_medical = (bot_obj and (bot_obj.category == "medical" or bot_obj.vertical == "healthcare"))
                    if is_medical:
                        medical_trigger_words = [
                            "mg", "dosage", "dose", "prescription", "prescribe", "medication", 
                            "drug", "therapy", "treatment", "diagnos", "clinical", "administer"
                        ]
                        if any(w in full_resp.lower() for w in medical_trigger_words):
                            disclaimer = "\n\n**⚠️ Disclaimer:** This response is generated based on available medical reference documentation. Please cross-reference standard medical catalogs and consult a licensed practitioner prior to administering patient care or prescribing medication."
                            full_resp += disclaimer
                            yield f"data: {json.dumps({'text': disclaimer})}\n\n"

                    chat_meta["source"] = resolve_final_source(full_resp, chat_meta["source"])
                    # Phase 100: Immutable Audit Finalization
                    AuditManager.log_event(
                        db=db,
                        tenant_id=tenant_id,
                        action="agent_response",
                        actor_id=current_user.get("user_id"),
                        resource_type="conversation",
                        resource_id=str(conversation_id),
                        metadata={
                            "bot_id": bot_id,
                            "source": chat_meta["source"],
                            "cost": total_cost,
                            "trace_id": trace_id,
                            "model_version": _bot_model,
                            "provider": _chat_provider,
                            "reasoning": chat_meta["reasoning"] 
                        }
                    )
                    
                    # Enterprise Phase: Event Dispatching (The Bus)
                    # Adheres to Invariant 1 (Metadata) and Invariant 10 (Traceability)
                    asyncio.create_task(dispatch_agent_event(
                        event_type="agent_response_completed",
                        tenant_id=tenant_id,
                        bot_id=bot_id,
                        trace_id=trace_id,
                        metadata={
                            "conversation_id": conversation_id,
                            "source": chat_meta["source"],
                            "cost": total_cost,
                            "model": _bot_model,
                            "provider": _chat_provider,
                            "reasoning": chat_meta["reasoning"]
                        }
                    ))

                    new_bot_msg = Message(
                        conversation_id=conversation_id, 
                        role="bot", 
                        content=full_resp, 
                        rag_confidence=rag_confidence, 
                        data_source=chat_meta["source"],
                        ttft_ms=ttft_ms,
                        cost=total_cost,
                        audit_id=audit_record.id if audit_record else None,
                        model_version=_bot_model,
                        model_provider=_chat_provider
                    )
                    db.add(new_bot_msg)
                    db.commit()
                    
                    # HTI-1 Rule: Active Groundedness Evaluation
                    # Trigger background "Judge LLM" task
                    if context_chunks:
                        full_context = "\n---\n".join(context_chunks)
                        start_background_evaluation(
                            db=db,
                            message_id=new_bot_msg.id,
                            query=masked_query,
                            answer=full_resp,
                            context=full_context,
                            provider=_chat_provider,
                            model_name=_bot_model
                        )
                    
                    # Priya Patel Goal #2: Financial Quota Tracking
                    logger.info(f"[Chat] Recording usage for tenant {tenant_id}, bot {bot_id}: ${total_cost:.6f}")
                    record_usage(db, tenant_id, amount=total_cost, bot_id=bot_id)
                    db.commit()
                    
                    # Phase 620: Final Metadata Push to correct UI labelling
                    yield f"event: metadata\ndata: {json.dumps({'data_source': chat_meta['source']})}\n\n"
        except Exception as e: 
            logger.error(f"[Chat] Stream failed: {e}")
            yield f"event: error\ndata: {str(e)}\n\n"
    
    return StreamingResponse(stream_generator(), media_type="text/event-stream")
