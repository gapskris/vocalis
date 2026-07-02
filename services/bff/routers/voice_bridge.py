import asyncio
import json
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.orm import Session
import uuid
import httpx

from core.config import settings
from core.security import get_current_user_ws
from database import get_db
from utils.logger import logger
from models import Bot, Message, Tenant
from routers.voice import _strip_markdown
from core.clients.llm_router import llm_router_client, TranslateRequest
from router_logic.guardrails.voice_distress import VoiceDistressGuardrail

router = APIRouter(prefix="/api/voice", tags=["Voice"])

# Service URLs from settings
VOICE_STT_URL = settings.VOICE_STT_URL
VOICE_TTS_URL = settings.VOICE_TTS_URL
LLM_ROUTER_URL = settings.LLM_ROUTER_URL
RAG_SERVICE_URL = settings.RAG_SERVICE_URL
LLM_ROUTER_API_KEY = settings.LLM_ROUTER_API_KEY
# Use LLM_ROUTER_API_KEY for Voice as inherited security gatekeeper
VOICE_API_KEY = getattr(settings, "VOICE_API_KEY", LLM_ROUTER_API_KEY)

# Module-level registry to track active streaming tasks for interruption (Barge-in)
# key: session_trace_id, value: asyncio.Task
active_stream_tasks: dict[str, asyncio.Task] = {}

@router.websocket("/bridge")
async def voice_bridge(
    websocket: WebSocket,
    db: Session = Depends(get_db)
):
    """
    Real-time Voice Bridge WebSocket.
    Pipelined flow: Binary Audio -> Whisper STT -> LLM Stream -> Sentence split -> Piper TTS -> Binary Audio
    """
    await websocket.accept()
    
    # 1. Authenticate (Simple token check for WS)
    # Note: depends(get_current_user) might not work directly for WS in some FastAPI versions
    # but let's assume we have a helper or use a simple query param for now.
    user_info = None
    try:
        # Expecting 'token' in query params
        token = websocket.query_params.get("authtoken")
        if not token:
            await websocket.send_json({"error": "Unauthorized: Missing token"})
            await websocket.close(code=1008)
            return
        
        user_info = get_current_user_ws(token, db)
        if not user_info:
            await websocket.send_json({"error": "Unauthorized: Invalid token"})
            await websocket.close(code=1008)
            return
            
        tenant_id = user_info.get("tenant_id")
        user_id = user_info.get("user_id")
    except Exception as e:
        logger.error(f"WS Auth failed: {e}")
        await websocket.close(code=1008)
        return

    # Generate a unique session Trace ID for this bridge connection
    session_trace_id = websocket.query_params.get("trace_id", f"ws_{uuid.uuid4().hex[:8]}")
    logger.info(f"Voice Bridge connected for user {user_id} | Trace: {session_trace_id}")
    
    bot_id = None
    conversation_id = None
    audio_buffer = bytearray()
    
    try:
        while True:
            # Wait for message (either text/json for config or binary for audio)
            message = await websocket.receive()
            
            if "bytes" in message:
                # Accumulate binary audio data
                audio_buffer.extend(message["bytes"])
                
                # --- Proactive Barge-in Hardening ---
                # If we are currently streaming AI response, check if we should interrupt immediately
                if session_trace_id in active_stream_tasks and bot_id:
                    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == tenant_id).first()
                    if bot and bot.voice_barge_in_enabled:
                        # We don't wait for silence detection here; the arrival of new bytes during playback 
                        # triggers an immediate 'Neural Pause' to ensure sub-100ms response.
                        logger.info(f"🌊 [Proactive Barge-in] Interrupting stream for Trace: {session_trace_id}")
                        active_stream_tasks[session_trace_id].cancel()
                        del active_stream_tasks[session_trace_id]
                        await websocket.send_json({"status": "interrupted", "message": "Neural stream paused by user interjection."})
                
                # Module 2 & 6: Real-time Server-side VAD Check
                if len(audio_buffer) > 8000: # ~250ms
                    if not bot_id: continue
                    vad_result = await _run_vad(audio_buffer[-16000:], session_trace_id)
                    if not vad_result.get("is_speech", True):
                        if len(audio_buffer) > 16000:
                            logger.info(f"Silence detected via Server-side VAD. Triggering pipeline | Trace: {session_trace_id}")
                            await _handle_audio_processing(
                                websocket, audio_buffer, bot_id, conversation_id, 
                                tenant_id, user_id, session_trace_id, db
                            )
                            audio_buffer = bytearray()
                continue
                
            elif "text" in message:
                data = json.loads(message["text"])
                command = data.get("command")
                
                if command == "start":
                    bot_id = data.get("bot_id")
                    conversation_id = data.get("conversation_id")
                    logger.info(f"Starting voice session for bot {bot_id}")
                    
                elif command == "supervisor_audio":
                    # Zenith: Whisper Mode Override
                    # A supervisor can inject audio bits directly to the user
                    audio_b64 = data.get("audio_b64")
                    if audio_b64:
                        import base64
                        supervisor_bits = base64.b64decode(audio_b64)
                        logger.info(f"🎙️ [V2 WHISPER] Supervisor injecting audio for Trace: {session_trace_id}")
                        await websocket.send_bytes(supervisor_bits)
                        
                elif command == "process_audio":
                    # Fallback for manual trigger
                    await _handle_audio_processing(
                        websocket, audio_buffer, bot_id, conversation_id, 
                        tenant_id, user_id, session_trace_id, db
                    )
                    audio_buffer = bytearray()
                    # Client-initiated interruption (Barge-in)
                    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == tenant_id).first()
                    if bot and bot.voice_barge_in_enabled:
                        if session_trace_id in active_stream_tasks:
                            logger.info(f"Barge-in triggered for bot {bot_id} | Trace: {session_trace_id}")
                            active_stream_tasks[session_trace_id].cancel()
                            # Notify client interruption was handled
                            await websocket.send_json({"status": "interrupted", "message": "Backend stream cancelled."})
                        else:
                            logger.debug(f"Interrupt received but no active task found for {session_trace_id}")
                    else:
                        logger.warning(f"Interrupt ignored: Barge-in is DISABLED for bot {bot_id}")

    except WebSocketDisconnect:
        logger.info(f"Voice Bridge disconnected | Trace: {session_trace_id}")
        # Forensic Safety: Explicitly cancel and cleanup any orphaned streaming tasks
        if session_trace_id in active_stream_tasks:
            logger.info(f"Cleaning up orphaned task for Trace: {session_trace_id}")
            active_stream_tasks[session_trace_id].cancel()
            # registry removal will be handled by the task's 'finally' block
    except Exception as e:
        logger.error(f"Voice Bridge error: {e}")
        try:
            await websocket.send_json({"error": str(e)})
        except: pass

async def _run_vad(audio_bytes: bytes, trace_id: str) -> dict:
    """Helper: Perform server-side Voice Activity Detection."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            files = {"file": ("chunk.wav", audio_bytes, "audio/wav")}
            resp = await client.post(
                f"{VOICE_STT_URL}/vad",
                files=files,
                headers={"X-API-Key": VOICE_API_KEY, "X-Trace-ID": trace_id}
            )
            if resp.status_code == 200:
                return resp.json()
        except Exception as e:
            logger.error(f"VAD request failed: {e}")
    return {"is_speech": True} # Default to speech on error to avoid cutting off user

async def _handle_audio_processing(
    websocket: WebSocket,
    audio_buffer: bytearray,
    bot_id: int,
    conversation_id: int,
    tenant_id: int,
    user_id: int,
    session_trace_id: str,
    db: Session
):
    """Orchestrates the transition from binary audio to LLM/TTS generation."""
    if not audio_buffer: return
    
    await websocket.send_json({"status": "processing_stt"})
    
    # 1. STT (Whisper)
    stt_result = await _run_stt(audio_buffer, bot_id, tenant_id, session_trace_id, db)
    
    user_text = stt_result.get("text", "").strip()
    detected_lang = stt_result.get("language", "en")
    
    if not user_text:
        # Silently ignore if no meaningful text was transcribed
        return

    await websocket.send_json({"status": "stt_complete", "text": user_text, "language": detected_lang})
    
    # --- Institutional Emergency Shield ---
    is_emergency, signals = VoiceDistressGuardrail.check_distress(user_text)
    if is_emergency:
        logger.warning(f"🚨 [EMERGENCY] High distress detected in Trace {session_trace_id}: {signals}")
        await websocket.send_json({
            "status": "emergency_escalation", 
            "message": "High distress or emergency detected. We recommend contacting emergency services immediately.",
            "signals": signals
        })
        # Note: We continue the LLM loop but the UI should now show an alert.
    
    # Interruption Safety: Handle Barge-in by cancelling existing streams
    if session_trace_id in active_stream_tasks:
        logger.info(f"Interrupting existing stream for new utterance | Trace: {session_trace_id}")
        active_stream_tasks[session_trace_id].cancel()
        del active_stream_tasks[session_trace_id]

    # 2. Start LLM & TTS Pipeline
    task = asyncio.create_task(_process_llm_and_tts_stream(
        websocket, user_text, bot_id, conversation_id, tenant_id, user_id, session_trace_id, db, detected_lang
    ))
    active_stream_tasks[session_trace_id] = task

async def _run_stt(audio_bytes: bytes, bot_id: int, tenant_id: int, trace_id: str, db: Session) -> dict:
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == tenant_id).first()
    if not bot:
        return {"error": "Bot not found"}
        
    # Module 2: Fetch automated VAD tuning from Bot config
    vad_threshold = getattr(bot, "stt_vad_threshold", 0.5) or 0.5
    min_speech_ms = getattr(bot, "stt_vad_min_speech_ms", 250) or 250

    async with httpx.AsyncClient(timeout=30.0) as client:
        files = {"file": ("audio.webm", audio_bytes, "audio/webm")}
        data = {
            "task": "transcribe",
            "vad_threshold": vad_threshold,
            "min_speech_duration_ms": min_speech_ms
        }
        resp = await client.post(
            f"{VOICE_STT_URL}/transcribe", 
            data=data, 
            files=files,
            headers={"X-API-Key": VOICE_API_KEY, "X-Trace-ID": trace_id}
        )
        return resp.json()

async def _process_llm_and_tts_stream(
    websocket: WebSocket,
    user_text: str,
    bot_id: int,
    conversation_id: int,
    tenant_id: int,
    user_id: int,
    trace_id: str,
    db: Session,
    language: str = "en"
):
    """
    Streams LLM tokens, breaks into sentences, and streams TTS audio concurrently.
    """
    try:
        bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == tenant_id).first()
        if not bot:
            await websocket.send_json({"error": "Bot not found or unauthorized"})
            return
        
        # Prepare LLM request (streaming)
        # Module 4: Set is_voice=True to activate spoken-style enforcement in LLM Router
        voice_max_sentences = getattr(bot, "voice_max_sentences", 3) or 3
        llm_payload = {
            "prompt": user_text,
            "session_id": f"ws_voice_{user_id}_{bot_id}",
            "system_prompt": bot.system_prompt if bot else "You are a helpful assistant.",
            "provider": bot.provider if bot else "groq",
            "model_name": bot.model_name if bot else settings.GROQ_MODEL,
            "is_voice": True,                            # Module 4: Voice channel flag
            "voice_max_sentences": voice_max_sentences,  # Module 4: Per-bot sentence cap
            
            # V2 Institutional Synchronization
            "v2_mode": getattr(bot, "v2_mode", False),
            "vertical": getattr(bot, "vertical", "general"),
            "is_local_only": getattr(bot, "is_local_only", False),
        }
        
        # We need a sentence buffer to avoid choppy TTS
        current_sentence = ""
        full_ai_text = ""
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream(
                "POST",
                f"{LLM_ROUTER_URL}/api/rag_llm_stream",
                json=llm_payload,
                headers={"X-API-Key": LLM_ROUTER_API_KEY, "X-Trace-ID": trace_id}
            ) as response:
                
                current_event = "data"
                async for line in response.aiter_lines():
                    if line.startswith("event: "):
                        current_event = line[7:].strip()
                        continue
                    if not line.startswith("data: "):
                        continue
                        
                    try:
                        chunk_data = json.loads(line[6:])
                        
                        # Handle Event-Specific Logic
                        if current_event == "agent_action":
                            logger.info(f"⚙️ [V2 HITL] Tool Action Detected: {chunk_data.get('tool')}")
                            await websocket.send_json({"status": "agent_action", "tool": chunk_data.get("tool")})
                            continue
                        elif current_event == "metadata" and chunk_data.get("shadow_mode_active"):
                            logger.warning(f"⏸️ [V2 HITL] Shadow Mode Active. Pausing Voice Bridge for Trace: {trace_id}")
                            await websocket.send_json({"status": "hitl_paused", "message": "Institutional verification required."})
                            continue
                            
                        # Standard Data Chunk Processing
                        text_chunk = chunk_data.get("text", "")
                        full_ai_text += text_chunk
                        current_sentence += text_chunk
                        
                        # Check for sentence end (simple heuristic)
                        if any(text_chunk.endswith(p) for p in [".", "?", "!", "\n"]):
                            sentence_to_play = current_sentence.strip()
                            if len(sentence_to_play) > 5: # Avoid playing tiny fragments
                                # ... (Rest of translation/TTS logic)
                                # --- TRANSLATION LOOP ---
                                # If the user spoke a different language, translate the AI response back to that language
                                if language != "en":
                                    logger.info(f"Translating sentence to {language}: {sentence_to_play[:30]}...")
                                    sentence_to_play = await llm_router_client.translate(
                                        TranslateRequest(
                                            text=sentence_to_play,
                                            target_lang=language,
                                            tenant_id=str(tenant_id),
                                            bot_id=bot_id
                                        ),
                                        trace_id=trace_id
                                    )
                                
                                await websocket.send_json({"status": "tts_starting", "text": sentence_to_play, "language": language})
                                # Call TTS and stream binary result
                                audio_bits = await _get_tts_audio(
                                    text=sentence_to_play, 
                                    trace_id=trace_id, 
                                    language=language,
                                    provider=bot.tts_provider,
                                    voice=bot.tts_voice_id,
                                    speaker_wav=bot.tts_cloning_reference
                                )
                                if audio_bits:
                                    await websocket.send_bytes(audio_bits)
                                current_sentence = ""
                                
                    except Exception as e:
                        logger.warning(f"Error parsing LLM stream chunk: {e}")

        # Handle any remaining text
        if current_sentence.strip():
            sentence_to_play = current_sentence.strip()
            if language != "en":
                sentence_to_play = await llm_router_client.translate(
                    TranslateRequest(
                        text=sentence_to_play,
                        target_lang=language,
                        tenant_id=str(tenant_id),
                        bot_id=bot_id
                    ),
                    trace_id=trace_id
                )
            audio_bits = await _get_tts_audio(
                text=sentence_to_play, 
                trace_id=trace_id, 
                language=language,
                provider=bot.tts_provider,
                voice=bot.tts_voice_id,
                speaker_wav=bot.tts_cloning_reference
            )
            if audio_bits:
                await websocket.send_bytes(audio_bits)
        
        await websocket.send_json({"status": "completed", "full_text": full_ai_text})
        
        # Persist messages (Async)
        # In a real app, you'd want to handle conversation_id creation if missing
        if conversation_id:
            db.add(Message(conversation_id=conversation_id, role="user", content=user_text))
            db.add(Message(conversation_id=conversation_id, role="bot", content=full_ai_text))
            db.commit()

    except asyncio.CancelledError:
        logger.info(f"Stream task cancelled for Trace: {trace_id}")
        # Optionally send a final JSON to client if needed, but usually cancellation implies silence
    except Exception as e:
        logger.error(f"Stream pipeline failed: {e}")
        await websocket.send_json({"error": "Internal pipeline error"})
    finally:
        # Cleanup registry
        if trace_id in active_stream_tasks and active_stream_tasks[trace_id] == asyncio.current_task():
            del active_stream_tasks[trace_id]

async def _get_tts_audio(
    text: str, 
    trace_id: str, 
    language: str = "en",
    provider: str = "piper",
    voice: Optional[str] = None,
    speaker_wav: Optional[str] = None
) -> Optional[bytes]:
    """Helper: Text -> TTS binary"""
    # Module 4: Layer 2 at TTS boundary - use full phonetic filter
    try:
        from utils.voice_filter import apply_voice_filter
        clean_text = apply_voice_filter(text, max_sentences=99)  # No cap here, cap already applied at LLM
    except ImportError:
        clean_text = _strip_markdown(text)  # Fallback to basic strip
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            payload = {
                "text": clean_text, 
                "language": language,
                "provider": provider or "piper",
                "voice": voice,
                "speaker_wav": speaker_wav
            }
            resp = await client.post(
                f"{VOICE_TTS_URL}/synthesize",
                json=payload,
                headers={"X-API-Key": VOICE_API_KEY, "X-Trace-ID": trace_id}
            )
            if resp.status_code == 200:
                return resp.content
            else:
                logger.error(f"TTS service returned error: {resp.status_code} - {resp.text}")
        except Exception as e:
            logger.error(f"TTS pipeline call failed: {e}")
    return None
