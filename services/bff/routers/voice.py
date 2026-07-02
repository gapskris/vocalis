from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends, Request, status
import httpx
from core.config import settings
from core.security import get_current_user
from utils.logger import logger
from database import get_db
from sqlalchemy.orm import Session
from models import Bot, Conversation, Message, BotPromptVersion, Tenant
from core.clients.llm_router import llm_router_client, TranslateRequest
from quotas import check_tenant_quota, record_usage
import time
import re
import os
import uuid
from utils.text_helpers import is_greetings_query, sanitize_html, post_process_llm_response

# Post-processing sanitizer: strip any HTML tags the LLM outputs (e.g. <br>, <b>, <i>)
# These break Markdown rendering in the frontend. This is the guaranteed server-side fix.
_HTML_TAG_RE = re.compile(r'<(?:br\s*/?>|/?(b|i|p|span|div|strong|em)\b[^>]*)>', re.IGNORECASE)

def _clean_ai_text(text: str) -> str:
    """Sanitize HTML and remove technical markdown escapes (like escaped pipes) for the UI bubble."""
    if not text: return ""
    
    # 1. Replace <br> / <br/> / <br /> with space
    text = re.sub(r'<br\s*/?>', ' ', text, flags=re.IGNORECASE)
    
    # 2. Strip remaining inline html tags (<b>, <i>, <span>, etc.)
    text = re.sub(r'</?(?:b|i|p|span|div|strong|em)\b[^>]*>', '', text, flags=re.IGNORECASE)
    
    # 3. Clean up UI artifacts: Replace escaped pipes (\|) with a nice separator (• or , )
    # This prevents the backslash from showing up in the chat bubble.
    text = text.replace(r'\|', ' • ')
    
    # 4. Remove any remaining dangling backslashes
    text = text.replace('\\', '')
    
    return text

def _strip_markdown(text: str) -> str:
    """Remove markdown formatting and Reference block for audio synthesis (TTS)."""
    if not text: return ""
    
    # 1. Remove entire References block if present
    if "References:" in text:
        text = text.split("References:", 1)[0]
    text = text.strip()
    
    # 2. Strip bracketed citations like [1], [16] (including preceding space)
    text = re.sub(r'\s*\[\d+\]', '', text)

    # 3. Handle escaped pipes first to avoid leaving a trailing backslash
    text = text.replace(r'\|', ', ')
    
    # 2. Replace standard pipes with commas for natural pauses in tables
    text = text.replace('|', ', ')
    
    # 3. Strip backslashes completely
    text = text.replace('\\', '')
    
    # 4. Strip headers (e.g. # Header) - more aggressive multiline
    text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)
    
    # 5. Strip bold/italic (**bold**, __bold__, *italic*, _italic_)
    text = re.sub(r'(\*\*|__)(.*?)\1', r'\2', text, flags=re.DOTALL)
    text = re.sub(r'(\*|_)(.*?)\1', r'\2', text, flags=re.DOTALL)
    
    # 6. Strip code backticks (`code`, ```code```)
    text = re.sub(r'(`{1,3})(.*?)\1', r'\2', text, flags=re.DOTALL)
    
    # 7. Strip list markers (- , * , 1. )
    text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\s*\d+\.\s+', '', text, flags=re.MULTILINE)

    # 8. Simplify links: [text](url) -> text
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    
    # 9. Normalize whitespace and handle newlines as pauses
    text = re.sub(r'\n+', '. ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text

router = APIRouter(prefix="/api/voice", tags=["Voice"])

# Service URLs
VOICE_STT_URL = settings.VOICE_STT_URL
VOICE_TTS_URL = settings.VOICE_TTS_URL
LLM_ROUTER_URL = settings.LLM_ROUTER_URL
RAG_SERVICE_URL = settings.RAG_SERVICE_URL

RAG_API_KEY = settings.RAG_API_KEY
LLM_ROUTER_API_KEY = settings.LLM_ROUTER_API_KEY
# Use LLM_ROUTER_API_KEY for Voice as inherited security gatekeeper
VOICE_API_KEY = getattr(settings, "VOICE_API_KEY", LLM_ROUTER_API_KEY)

@router.get("/health")
async def voice_health(request: Request):
    """Checks the health of internal voice services (STT, TTS)."""
    u_hex = uuid.uuid4().hex
    trace_id = request.headers.get("X-Trace-ID", f"health_{u_hex[:8]}")
    async with httpx.AsyncClient(timeout=5.0, trust_env=False) as client:
        try:
            headers = {"X-API-Key": VOICE_API_KEY, "X-Trace-ID": trace_id}
            stt_resp = await client.get(f"{VOICE_STT_URL}/health", headers=headers)
            tts_resp = await client.get(f"{VOICE_TTS_URL}/health", headers=headers)
            return {
                "status": "ok",
                "stt": stt_resp.json() if stt_resp.status_code == 200 else "error",
                "tts": tts_resp.json() if tts_resp.status_code == 200 else "error",
                "trace_id": trace_id
            }
        except Exception as e:
            return {"status": "degraded", "detail": str(e), "trace_id": trace_id}

@router.get("/greeting")
async def get_voice_greeting(bot_id: int):
    """Returns a high-quality initial greeting for the bot."""
    default_text = "Hello! I am your AI assistant. I'm ready to help you."
    async with httpx.AsyncClient(timeout=10.0, trust_env=False) as client:
        try:
            g_hex = uuid.uuid4().hex
            headers = {"X-API-Key": VOICE_API_KEY, "X-Trace-ID": f"greet_{g_hex[:8]}"}
            tts_resp = await client.post(
                f"{VOICE_TTS_URL}/synthesize",
                json={"text": default_text, "voice": "en_US-lessac-medium"},
                headers=headers
            )
            if tts_resp.status_code == 200:
                import base64
                audio_b64 = base64.b64encode(tts_resp.content).decode("utf-8")
                return {"audio": audio_b64, "text": default_text}
        except Exception as e:
            logger.warning(f"TTS greeting failed: {e}")
    return {"audio": None, "text": default_text}

async def _get_stt_transcript(audio: UploadFile, bot: Bot, trace_id: str, language: Optional[str] = None) -> dict:
    """Helper: Audio -> STT (Whisper) with Dynamic Keyword Hinting"""
    
    # --- Dynamic Context Extraction (Generic & Automated Clean-up) ---
    doc_keywords = []
    GLUE_WORDS = {"com", "html", "www", "http", "https", "trubotai", "botpenguin", "pdf", "docx", "csv"}
    
    # Industry-specific competitor hints (Anti-hallucination for Hybrid mode)
    # This helps Whisper hear "Bajaj" or "Mahindra" instead of "Prajana" or "applicators"
    INDUSTRY_HINTS = {
        "motorcycle": ["Bajaj", "Mahindra", "TVS", "Honda", "Yamaha", "Suzuki", "Royal Enfield", "Kawasaki", "Competitors"],
        "scooter": ["Bajaj", "Mahindra", "TVS", "Honda", "Suzuki", "Ather", "Ola", "Competitors"],
        "bike": ["Bajaj", "Mahindra", "TVS", "Honda", "Yamaha", "Suzuki", "Royal Enfield", "Kawasaki", "Competitors"]
    }
    
    for ds in bot.data_sources:
        clean_name = os.path.splitext(ds.source_name)[0]
        name_parts = re.findall(r'[A-Za-z0-9]+', clean_name)
        doc_keywords.extend([p for p in name_parts if len(p) > 2 and p.lower() not in GLUE_WORDS])
    
    # Strictly deduplicate
    unique_keywords = set(doc_keywords)
    
    # Inject Industry Context based on what we see in keywords/description
    combined_content = f"{(bot.name or '')} {(bot.description or '')} {' '.join(unique_keywords)}".lower()
    for trigger, extras in INDUSTRY_HINTS.items():
        if trigger in combined_content:
            unique_keywords.update(extras)

    kw_list = list(unique_keywords)
    final_keywords = kw_list[:15]
    
    # Build a NATURAL PHRASED prompt
    clean_desc = re.sub(r'[^a-zA-Z0-9 ]', '', (bot.description or "")[:80])
    stt_hints = f"This is an AI assistant named {bot.name}. Relevant topics include: {', '.join(final_keywords)}. {clean_desc}."
    
    async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
        target_lang = language.strip() if language and language.strip() else None
        stt_data = {
            "task": "transcribe", 
            "language": target_lang,
            "initial_prompt": stt_hints,
            "vad_threshold": bot.stt_vad_threshold or 0.5,
            "min_speech_duration_ms": bot.stt_vad_min_speech_ms or 250
        }
        
        try:
            audio_content = await audio.read()
            stt_resp = await client.post(
                f"{VOICE_STT_URL}/transcribe",
                data=stt_data,
                files={"file": (audio.filename, audio_content, audio.content_type)},
                headers={"X-API-Key": VOICE_API_KEY, "X-Trace-ID": trace_id}
            )
        except Exception as e:
            logger.error(f"STT Connection Error to {VOICE_STT_URL}: {str(e)}")
            raise HTTPException(status_code=500, detail=f"STT service unreachable: {str(e)}")
        
        if stt_resp.status_code != 200:
            logger.error(f"STT Failed with status {stt_resp.status_code}: {stt_resp.text}")
            raise HTTPException(status_code=500, detail="Transcription service failed")
        
        return stt_resp.json()

async def _get_ai_response(user_text: str, bot: Bot, tenant_id: int, user_id: Optional[int], trace_id: str, db: Session, session_id: Optional[str] = None) -> dict:
    """Helper: Text -> RAG -> LLM"""
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    global_sys_prompt = tenant.global_system_prompt if tenant else ""
    
    bot_prompt = bot.system_prompt
    if bot.published_prompt_id:
        pub = db.query(BotPromptVersion).filter(BotPromptVersion.id == bot.published_prompt_id).first()
        if pub: bot_prompt = pub.prompt_text

    sys_prompt = f"{global_sys_prompt}\n\n{bot_prompt}" if global_sys_prompt else bot_prompt

    # RAG Context
    context = ""
    rag_confidence = 0.0
    data_source = "AI Knowledge"
    
    if is_greetings_query(user_text):
        pass # No RAG for greetings
    else:
        assistant_id = f"tenant_{tenant_id}_bot{bot.tenant_bot_index}"
        async with httpx.AsyncClient(timeout=10.0, trust_env=False) as client:
            rag_resp = await client.post(
                f"{RAG_SERVICE_URL}/query", 
                data={"assistant": assistant_id, "query": user_text, "bot_name": bot.name, "top_k": 5},
                headers={"X-API-Key": RAG_API_KEY, "X-Trace-ID": trace_id}
            )
            if rag_resp.status_code == 200:
                rag_result = rag_resp.json()
                context = rag_result.get("context", "")
                results = rag_result.get("results", [])
                if results:
                    rag_confidence = max([r.get("score", 0) for r in results])
                    is_cached = rag_result.get("is_cached", False)
                    if rag_confidence > 0.3: 
                        data_source = "Knowledge Base (cached)" if is_cached else "Knowledge Base"

    PROVIDER_ENV_MODEL_MAP = {
        "ollama":    settings.OLLAMA_MODEL,
        "groq":      settings.GROQ_MODEL,
        "openai":    settings.OPENAI_MODEL,
        "mistral":   settings.MISTRAL_MODEL,
        "anthropic": settings.ANTHROPIC_MODEL,
    }

    voice_provider = bot.provider or settings.SYSTEM_DEFAULT_PROVIDER
    voice_model = bot.model_name or PROVIDER_ENV_MODEL_MAP.get(voice_provider) or None
    voice_api_key = bot.api_key or None

    # Phase 24: Configurable Strategy Selection
    is_hybrid = getattr(settings, "VOCALIS_GUARDRAIL_STRATEGY", "strict").lower() == "hybrid"
    
    if is_hybrid:
        # CONSUMER MARKET / LABELER MODE: Detailed, attributed, and plain-text
        VOICE_FORMATTING_INSTRUCTION = (
            "[VOICE SYSTEM RULE]: Use plain, conversational English only. "
            "NEVER use markdown characters like bolding (**), italics (_), or bullet points (-). "
            "Avoid HTML tags entirely. This response will be read aloud by a Text-to-Speech engine.\n\n"
        )
        VOICE_SOURCE_ATTRIBUTION = (
            "[ATTRIBUTION RULE]: You MUST explicitly state the source of your information in your speech. "
            "1. If info is strictly from context: Start with 'Based on our knowledge base'. "
            "2. If info is outside context (General Knowledge): Start with 'Based on general information'. "
            "3. If info is a mix (Hybrid): Use 'Based on our knowledge base and general information'. "
            "NEVER use markdown like '**Company Name**'. Just say the name naturally.\n\n"
        )
        voice_prompt = (
            VOICE_FORMATTING_INSTRUCTION + 
            VOICE_SOURCE_ATTRIBUTION + 
            f"{sys_prompt}\n\nVOICE OPTIMIZATION: Provide a full, detailed comparison or answer. "
            "Do not limit yourself to short sentences. Information depth is a priority, but stay in plain text."
        )
    else:
        # FINANCE / MEDICAL / STRICT MODE: Concise and strictly grounded
        VOICE_FORMATTING_INSTRUCTION = (
            "[VOICE SYSTEM RULE]: Use plain, conversational English only. "
            "NEVER use markdown characters like bolding (**), italics (_), or bullet points (-). "
            "This response will be read aloud by a Text-to-Speech engine. "
            "Keep answers very short (1-2 sentences). "
            "If the provided documents do not contain the answer, explicitly state you are answering from general knowledge.\n\n"
        )
        voice_prompt = (
            VOICE_FORMATTING_INSTRUCTION + 
            f"{sys_prompt}\n\nVOICE OPTIMIZATION: Be extremely brief. Answer in 1 or 2 sentences ONLY."
        )

    async with httpx.AsyncClient(timeout=60.0, trust_env=False) as client:
        llm_payload = {
            "context": context,
            "prompt": user_text,
            "session_id": session_id or f"voice_{user_id}_{bot.id}",
            "system_prompt": voice_prompt,
            "provider": voice_provider,
            "model_name": voice_model,
            "api_key": voice_api_key,
            "tenant_id": str(tenant_id),
            "bot_id": bot.id
        }
        llm_resp = await client.post(
            f"{LLM_ROUTER_URL}/api/rag_llm",
            json=llm_payload,
            headers={"X-API-Key": LLM_ROUTER_API_KEY, "X-Trace-ID": trace_id}
        )

        FALLBACK_VOICE_REPLY = "I'm sorry, I had trouble processing that. Please try again."
        total_cost = 0.0 # Default

        if llm_resp.status_code != 200:
            logger.error(f"[Voice] LLM Failed: {llm_resp.text}")
            ai_text = FALLBACK_VOICE_REPLY
        else:
            resp_data = llm_resp.json()
            raw_answer = resp_data.get("answer", "")
            total_cost = resp_data.get("estimated_cost", 0.0)
            if resp_data.get("is_cached"):
                data_source = data_source.replace(" (cached)", "") + " (cached)"
            error_indicators = ["status code:", "all providers failed", "error:", "exception"]
            is_error_response = any(indicator in (raw_answer or "").lower() for indicator in error_indicators)

            if not raw_answer or is_error_response:
                logger.warning(f"[Voice] LLM returned error or empty: {raw_answer!r}")
                ai_text = FALLBACK_VOICE_REPLY
            else:
                # Apply centralized post-processing for UI text (Dedup + Formatting)
                ai_text = post_process_llm_response(raw_answer)
                ai_text = _clean_ai_text(ai_text)
                
                # Metadata-Driven Source Tagging for Hybrid Responses
                validation_mode = resp_data.get("validation_mode")
                
                # Heuristic fallback if metadata is missing or if AI mentions it explicitly
                is_ai_general = "general information" in ai_text.lower() or "general knowledge" in ai_text.lower()
                
                if validation_mode == "general_knowledge" or is_ai_general:
                    if data_source == "Knowledge Base":
                        data_source = "Knowledge Base + General AI"
                    else:
                        data_source = "General AI Knowledge"
                 
    return {
        "ai_text": ai_text,
        "rag_confidence": rag_confidence,
        "data_source": data_source,
        "cost": total_cost
    }

async def _get_tts_audio(ai_text: str, bot: Bot, trace_id: str, language: str = "en") -> Optional[str]:
    """Helper: Text -> TTS"""
    if not ai_text: return None
    
    tts_text = _strip_markdown(ai_text)
    
    async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
        try:
            tts_resp = await client.post(
                f"{VOICE_TTS_URL}/synthesize",
                json={
                    "text": tts_text, 
                    "language": language,
                    "engine": bot.tts_provider or "piper",
                    "voice_id": bot.tts_voice_id,
                    "length_scale": 0.88 # 0.85-0.90 is 'fast and quick' without being unreadable
                },
                headers={"X-API-Key": VOICE_API_KEY, "X-Trace-ID": trace_id}
            )
            if tts_resp.status_code == 200:
                import base64
                return base64.b64encode(tts_resp.content).decode("utf-8")
        except Exception as e:
            logger.error(f"TTS Connection Error: {e}")
    return None

@router.post("/transcribe")
async def transcribe_only(
    bot_id: int = Form(...),
    audio: UploadFile = File(...),
    conversation_id: Optional[int] = Form(None),
    language: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
    request: Request = None
):
    """Voice Step 1: Transcribe audio and show query bubble immediately."""
    trace_id = request.headers.get("X-Trace-ID", uuid.uuid4().hex[:12]) if request else uuid.uuid4().hex[:12]
    tenant_id = current_user.get("tenant_id")
    user_id = current_user.get("user_id")

    # Quota check
    is_allowed, quota_reason = check_tenant_quota(db, tenant_id)
    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Quota exceeded: {quota_reason}"
        )

    # Fetch bot
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == tenant_id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")

    stt_result = await _get_stt_transcript(audio, bot, trace_id, language)
    user_text = stt_result.get("text", "").strip()
    detected_lang = stt_result.get("language", "en")

    if not user_text:
        return {
            "user_text": "",
            "ai_text": "I didn't catch that. Could you please speak again?",
            "conversation_id": conversation_id,
            "detected_language": detected_lang
        }

    # Persistence Step 1: User Message & Create Conversation if new
    if not conversation_id:
        db_conv = Conversation(tenant_id=tenant_id, user_id=user_id, bot_id=bot_id, title=user_text[:50])
        db.add(db_conv); db.commit(); db.refresh(db_conv)
        conversation_id = db_conv.id
    
    db.add(Message(conversation_id=conversation_id, role="user", content=user_text))
    db.commit()

    return {
        "user_text": user_text,
        "conversation_id": conversation_id,
        "detected_language": detected_lang
    }

@router.post("/respond")
async def respond_only(
    user_text: str = Form(...),
    conversation_id: int = Form(...),
    bot_id: int = Form(...),
    language: str = Form("en"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
    request: Request = None
):
    u_hex = uuid.uuid4().hex
    trace_id = request.headers.get("X-Trace-ID", u_hex[:12]) if request else u_hex[:12]
    tenant_id = current_user.get("tenant_id")
    
    t_start = time.monotonic()
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == tenant_id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")

    ai_result = await _get_ai_response(user_text, bot, tenant_id, current_user.get("user_id"), trace_id, db)
    ai_text = ai_result["ai_text"]
    
    # --- TRANSLATION LOOP ---
    if language != "en":
        logger.info(f"Translating response to {language} for REST endpoint...")
        ai_text = await llm_router_client.translate(
            TranslateRequest(
                text=ai_text,
                target_lang=language,
                tenant_id=str(tenant_id),
                bot_id=bot_id
            ),
            trace_id=trace_id
        )

    audio_b64 = await _get_tts_audio(ai_text, bot, trace_id, language)
    
    # Persistence Step 2: Bot Message
    db.add(Message(
        conversation_id=conversation_id, 
        role="bot", 
        content=ai_text,
        rag_confidence=ai_result["rag_confidence"],
        data_source=ai_result["data_source"]
    ))
    db.commit()

    raw_duration = (time.monotonic() - t_start) * 1000
    duration = round(raw_duration, 1)
    record_usage(db, tenant_id, bot_id=bot_id, amount=ai_result.get("cost", 0.0))

    return {
        "ai_text": ai_text,
        "audio": audio_b64,
        "source": ai_result["data_source"],
        "ttft_ms": duration
    }

@router.post("/process")
async def process_voice(
    bot_id: int = Form(...),
    audio: UploadFile = File(...),
    conversation_id: Optional[int] = Form(None),
    language: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Unified Orchestrator (Legacy Support)"""
    # Re-use the steps
    res1 = await transcribe_only(bot_id, audio, conversation_id, language, current_user, db)
    if not res1["user_text"]:
        return {**res1, "audio": None, "source": "System"}
    
    # Pass the detected language to respond_only for translation loop
    res2 = await respond_only(
        user_text=res1["user_text"], 
        conversation_id=res1["conversation_id"], 
        bot_id=bot_id, 
        language=res1.get("detected_language", "en"),
        current_user=current_user, 
        db=db
    )
    
    return {**res1, **res2}
