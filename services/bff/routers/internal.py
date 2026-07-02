from fastapi import APIRouter, Depends, HTTPException, Header, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, Any, Dict

from database import get_db
from core.config import settings
from core.audit import AuditManager
from utils.logger import logger

router = APIRouter(prefix="/api/internal", tags=["internal"])

class AuditLogRequest(BaseModel):
    tenant_id: int
    action: str
    actor_id: Optional[int] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

def verify_internal_key(x_api_key: str = Header(...)):
    """Simple API Key verification for inter-service communication."""
    if x_api_key != settings.RAG_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid internal service key"
        )
    return True

@router.post("/audit/log", dependencies=[Depends(verify_internal_key)])
async def log_internal_audit_event(
    payload: AuditLogRequest,
    db: Session = Depends(get_db)
):
    """
    Exposes AuditManager.log_event to internal services (RAG, LLM Router).
    """
    try:
        event = AuditManager.log_event(
            db=db,
            tenant_id=payload.tenant_id,
            action=payload.action,
            actor_id=payload.actor_id,
            resource_type=payload.resource_type,
            resource_id=payload.resource_id,
            metadata=payload.metadata
        )
        return {"status": "ok", "audit_id": event.id, "hash": event.current_hash}
    except Exception as e:
        logger.error(f"Failed to log internal audit event: {e}")
        raise HTTPException(status_code=500, detail="Audit logging failed")
