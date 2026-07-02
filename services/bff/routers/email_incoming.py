from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Tenant
from loguru import logger
import json

router = APIRouter(prefix="/api/email", tags=["Omnichannel"])

@router.post("/incoming")
async def email_incoming_webhook(request: Request, db: Session = Depends(get_db)):
    """Institutional-Elite: SMTP/Postmark Email Receiver (Omnichannel Gateway).
    Normalizes incoming support emails into a Unified Request for the Brain.
    """
    try:
        body = await request.json()
        logger.info(f"📧 [EMAIL GW] Incoming support email received.")
        
        # 1. Normalize Request (Mocking Postmark JSON format)
        from_email = body.get("From")
        subject = body.get("Subject")
        text_body = body.get("TextBody")
        
        if not text_body:
            return {"status": "ignored", "reason": "No text body found"}

        # 2. Identify Tenant (Enterprise Normalization)
        # In production, we'd lookup by SMTP domain or metadata
        tenant = db.query(Tenant).first() # Fallback to first tenant for demo
        
        logger.info(f"📧 [EMAIL GW] Normalizing: '{subject}' from {from_email} -> Tenant {tenant.id}")
        
        return {
            "status": "success", 
            "normalized_request": {
                "text": f"Subject: {subject}\n\n{text_body}",
                "source": "email",
                "sender": from_email,
                "tenant_id": tenant.id
            }
        }
    except Exception as e:
        logger.error(f"❌ [EMAIL GW] Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
