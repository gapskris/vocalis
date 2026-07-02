from fastapi import APIRouter, Request, Response, Depends, HTTPException, Form
from sqlalchemy.orm import Session
import uuid
import urllib.parse
from database import get_db
from models import Bot, Tenant
from routers.voice import _get_ai_response, _strip_markdown
from utils.logger import logger

router = APIRouter(prefix="/api/twilio", tags=["Twilio Voice Bridge"])

def twiml_response(xml_content: str) -> Response:
    """Helper to return a TwiML XML response."""
    full_xml = f'<?xml version="1.0" encoding="UTF-8"?><Response>{xml_content}</Response>'
    return Response(content=full_xml, media_type="text/xml")

@router.post("/incoming")
async def twilio_incoming(
    bot_id: int,
    tenant_id: int,
    db: Session = Depends(get_db)
):
    """
    Step 1: Initial call entry.
    Triggered by Twilio when someone dials the number.
    Returns the greeting and starts the first <Gather>.
    """
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == tenant_id).first()
    if not bot:
        logger.error(f"Twilio Bridge: Bot {bot_id} not found for tenant {tenant_id}")
        return twiml_response("<Say>I'm sorry, this assistant is currently unavailable.</Say><Hangup/>")

    greeting = "Hello! I am your AI assistant. How can I help you today?"
    
    # We pass bot_id, tenant_id and a new conversation_id to the next step
    conv_id = uuid.uuid4().hex[:12]
    action_url = f"/api/proxy/api/twilio/process?bot_id={bot_id}&amp;tenant_id={tenant_id}&amp;conversation_id={conv_id}"

    xml = f"""
    <Say>{greeting}</Say>
    <Gather input="speech" action="{action_url}" method="POST" speechTimeout="auto">
        <Say>Please speak your question after the beep.</Say>
    </Gather>
    <Say>I didn't hear anything. Goodbye!</Say>
    """
    return twiml_response(xml)

@router.post("/process")
async def twilio_process(
    request: Request,
    bot_id: int,
    tenant_id: int,
    conversation_id: str,
    SpeechResult: str = Form(None),
    db: Session = Depends(get_db)
):
    """
    Step 2: Processing user speech.
    Twilio POSTs the SpeechResult here.
    We call the RAG/LLM pipeline and return the AI's response.
    """
    if not SpeechResult:
        # User didn't say anything or STT failed
        action_url = f"/api/proxy/api/twilio/process?bot_id={bot_id}&amp;tenant_id={tenant_id}&amp;conversation_id={conversation_id}"
        return twiml_response(f"""
            <Say>I'm sorry, I didn't catch that. Could you please repeat?</Say>
            <Gather input="speech" action="{action_url}" method="POST" speechTimeout="auto"/>
        """)

    logger.info(f"Twilio Bridge [Bot {bot_id}]: User said: {SpeechResult}")

    # Fetch bot
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == tenant_id).first()
    if not bot:
        return twiml_response("<Say>Internal error. Bot configuration lost.</Say><Hangup/>")

    # Call the existing RAG+LLM pipeline from voice.py
    # We use a synthetic user_id or None since this is a public PSTN call
    trace_id = f"twilio_{conversation_id}"
    try:
        ai_result = await _get_ai_response(
            user_text=SpeechResult,
            bot=bot,
            tenant_id=tenant_id,
            user_id=None,
            trace_id=trace_id,
            db=db,
            session_id=conversation_id
        )
        ai_text = ai_result["ai_text"]
    except Exception as e:
        logger.exception("Twilio Bridge: RAG/LLM pipeline failed")
        ai_text = "I'm sorry, I'm having trouble thinking right now. Please try again later."

    # Strip markdown for natural TTS
    clean_ai_text = _strip_markdown(ai_text)

    # Loop back to Gather for next turn
    action_url = f"/api/proxy/api/twilio/process?bot_id={bot_id}&amp;tenant_id={tenant_id}&amp;conversation_id={conversation_id}"
    
    xml = f"""
    <Say>{clean_ai_text}</Say>
    <Gather input="speech" action="{action_url}" method="POST" speechTimeout="auto">
        <Say>Do you have any other questions?</Say>
    </Gather>
    <Say>Thank you for calling. Goodbye!</Say>
    """
    return twiml_response(xml)
