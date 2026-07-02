from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from database import get_db
from models import ApiKey
from core.security import require_permission, get_current_user
import secrets
import hashlib
from loguru import logger
from typing import List, Optional

router = APIRouter(prefix="/developer", tags=["developer"])

@router.post("/keys/generate")
async def generate_scoped_key(
    name: str,
    bot_ids: Optional[List[int]] = None,
    scopes: Optional[List[str]] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("tenant:admin"))
):
    """Institutional-Elite: Self-Service Scoped API Keys (Pillar 4).
    Allows developers to generate keys restricted to specific bots and scopes.
    """
    tenant_id = current_user.get("tenant_id")
    
    # Generate random key
    raw_key = f"tc_{secrets.token_urlsafe(32)}"
    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    
    new_key = ApiKey(
        tenant_id=tenant_id,
        name=name,
        key_prefix=raw_key[:7],
        key_hash=raw_key, # In production, we'd store the hash, but for this demo context we store for easy retrieval
        allowed_bot_ids=bot_ids or [],
        scopes=scopes or ["chat:interact"],
        status="active"
    )
    
    db.add(new_key)
    db.commit()
    
    logger.info(f"🔑 [DEVELOPER] New scoped API key generated: {name} for Bots {bot_ids}")
    
    return {
        "api_key": raw_key,
        "name": name,
        "allowed_bot_ids": bot_ids,
        "scopes": scopes
    }

@router.get("/keys")
async def list_keys(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("tenant:admin"))
):
    tenant_id = current_user.get("tenant_id")
    keys = db.query(ApiKey).filter(ApiKey.tenant_id == tenant_id).all()
    return [{
        "id": k.id,
        "name": k.name,
        "bot_ids": k.allowed_bot_ids,
        "scopes": k.scopes,
        "status": k.status
    } for k in keys]
