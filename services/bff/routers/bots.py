from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
import httpx
from sqlalchemy.orm import Session
from sqlalchemy import func, case
from pydantic import BaseModel, Field, EmailStr, field_validator

from database import get_db
from models import Bot, BotPermission, BotPromptVersion, Message, Conversation, DataSource, KnowledgeConnector, User, UsageRecord
from core.security import get_current_user, require_admin
from core.limiter import limiter
from utils.audit import log_audit_event
from utils.logger import logger

from core.config import settings

router = APIRouter(prefix="/api/bots", tags=["Bots"])

RAG_SERVICE_URL = settings.RAG_SERVICE_URL
RAG_API_KEY = settings.RAG_API_KEY

def _mask_api_key(key: Optional[str]) -> Optional[str]:
    """Helper: Mask API Key for security (e.g. sk-12...abcd)"""
    if not key: return None
    if len(key) <= 8: return "*" * 8
    return f"{key[:6]}...{key[-4:]}"

# --- Schemas ---

class BotCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=50)
    description: Optional[str] = Field(None, max_length=500)
    system_prompt: Optional[str] = Field(None, max_length=2000)
    provider: Optional[str] = None # Default to None to allow LLM Router fallback logic
    model_name: Optional[str] = None
    api_key: Optional[str] = None
    category: Optional[str] = "general"
    is_public: Optional[bool] = False
    voice_barge_in_enabled: Optional[bool] = True
    voice_max_sentences: Optional[int] = 3   # Module 4: Max spoken sentences per voice response
    tts_provider: Optional[str] = "piper"
    tts_voice_id: Optional[str] = None
    stt_vad_threshold: Optional[float] = 0.5
    stt_vad_min_speech_ms: Optional[int] = 250
    allowed_origins: Optional[List[str]] = []
    
    # V2 Institutional Metadata
    v2_mode: Optional[bool] = False
    vertical: Optional[str] = "general"
    is_local_only: Optional[bool] = False

class BotUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=3, max_length=50)
    description: Optional[str] = Field(None, max_length=500)
    system_prompt: Optional[str] = Field(None, max_length=2000)
    provider: Optional[str] = None
    model_name: Optional[str] = None
    api_key: Optional[str] = None
    category: Optional[str] = None
    is_public: Optional[bool] = None
    voice_barge_in_enabled: Optional[bool] = None
    voice_max_sentences: Optional[int] = None
    tts_provider: Optional[str] = None
    tts_voice_id: Optional[str] = None
    stt_vad_threshold: Optional[float] = None
    stt_vad_min_speech_ms: Optional[int] = None
    allowed_origins: Optional[List[str]] = None
    ab_test_enabled: Optional[bool] = None
    variant_a_id: Optional[int] = None
    variant_b_id: Optional[int] = None
    variant_split: Optional[float] = None
    
    # V2 Institutional Metadata
    v2_mode: Optional[bool] = None
    vertical: Optional[str] = None
    is_local_only: Optional[bool] = None

class BotResponse(BaseModel):
    id: int
    tenant_id: int
    tenant_bot_index: Optional[int] = None
    name: str
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    provider: Optional[str] = None
    model_name: Optional[str] = None
    api_key: Optional[str] = None
    conversation_count: Optional[int] = 0
    total_messages: Optional[int] = 0
    unique_users: Optional[int] = 0
    data_sources_count: Optional[int] = 0
    last_activity: Optional[datetime] = None
    created_at: Optional[datetime] = None
    category: Optional[str] = None
    published_prompt_id: Optional[int] = None
    popular_queries: Optional[List[str]] = []
    is_public: bool = False
    voice_barge_in_enabled: bool = True
    voice_max_sentences: int = 3   # Module 4: Per-bot voice sentence cap
    tts_provider: str = "piper"
    tts_voice_id: Optional[str] = None
    stt_vad_threshold: float = 0.5
    stt_vad_min_speech_ms: int = 250
    allowed_origins: Optional[List[str]] = []
    ab_test_enabled: bool = False
    variant_a_id: Optional[int] = None
    variant_b_id: Optional[int] = None
    variant_split: float = 0.5
    
    # V2 Institutional Metadata
    v2_mode: bool = False
    vertical: str = "general"
    is_local_only: bool = False
    
    @field_validator("api_key")
    @classmethod
    def mask_key_for_ui(cls, v: Optional[str]) -> Optional[str]:
        return _mask_api_key(v)

    class Config:
        from_attributes = True

class BotMemberAdd(BaseModel):
    user_id: int
    role: str = "viewer"

class BotMemberUpdate(BaseModel):
    role: str
    category: Optional[str] = "general"
    created_at: Optional[datetime] = None
    conversation_count: Optional[int] = 0
    total_messages: Optional[int] = 0
    unique_users: Optional[int] = 0
    data_sources_count: Optional[int] = 0
    last_activity: Optional[datetime] = None
    popular_queries: Optional[List[str]] = []
    published_prompt_id: Optional[int] = None
    is_public: bool = False
    allowed_origins: Optional[List[str]] = []
    ab_test_enabled: bool = False
    variant_a_id: Optional[int] = None
    variant_b_id: Optional[int] = None
    variant_split: float = 0.5
    
    # V2 Institutional Metadata
    v2_mode: bool = False
    vertical: str = "general"
    is_local_only: bool = False
    
    class Config:
        from_attributes = True

class BotPromptVersionResponse(BaseModel):
    id: int
    bot_id: int
    prompt_text: str
    version_label: Optional[str]
    is_published: bool
    created_at: datetime
    class Config:
        from_attributes = True

class BotPermissionResponse(BaseModel):
    id: int
    bot_id: int
    user_id: int
    user_name: Optional[str] = None
    user_email: Optional[str] = None
    role: str
    created_at: datetime
    class Config:
        from_attributes = True

class BotPermissionCreate(BaseModel):
    user_id: int
    role: str

class InviteRequest(BaseModel):
    email: EmailStr
    role: str

class UserSearchResponse(BaseModel):
    id: int
    name: str
    email: str
    class Config:
        from_attributes = True

# --- Endpoints ---

@router.post("", response_model=BotResponse)
async def create_bot(
    bot: BotCreate, 
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    tenant_id = current_user.get("tenant_id")
    if not tenant_id:
        raise HTTPException(status_code=400, detail="tenant_id not found in token")
    
    existing_bot = db.query(Bot).filter(Bot.tenant_id == tenant_id, Bot.name == bot.name).first()
    if existing_bot:
        raise HTTPException(status_code=400, detail=f"A chatbot with the name '{bot.name}' already exists in your account.")

    max_index = db.query(func.max(Bot.tenant_bot_index)).filter(Bot.tenant_id == tenant_id).scalar()
    next_index = (max_index or 0) + 1
    
    db_bot = Bot(
        tenant_id=tenant_id,
        tenant_bot_index=next_index,
        name=bot.name,
        description=bot.description,
        system_prompt=bot.system_prompt,
        provider=bot.provider,
        model_name=bot.model_name,
        api_key=bot.api_key,
        category=bot.category,
        voice_barge_in_enabled=bot.voice_barge_in_enabled if bot.voice_barge_in_enabled is not None else True,
        tts_provider=bot.tts_provider or "piper",
        tts_voice_id=bot.tts_voice_id,
        stt_vad_threshold=bot.stt_vad_threshold if bot.stt_vad_threshold is not None else 0.5,
        stt_vad_min_speech_ms=bot.stt_vad_min_speech_ms if bot.stt_vad_min_speech_ms is not None else 250,
        v2_mode=bot.v2_mode or False,
        vertical=bot.vertical or "general",
        is_local_only=bot.is_local_only or False,
        last_activity=datetime.utcnow()
    )
    db.add(db_bot)
    db.flush() # Get the ID
    
    # Grant owner permission to the creator (FR-BOT-006)
    owner_perm = BotPermission(bot_id=db_bot.id, user_id=current_user.get("user_id"), role="owner")
    db.add(owner_perm)
    
    db.commit()
    db.refresh(db_bot)

    log_audit_event(db, tenant_id=tenant_id, user_id=current_user.get("user_id"), 
                    action="CREATE_BOT", resource_type="bot", resource_id=str(db_bot.id), metadata={"name": bot.name})
    return db_bot

@router.get("", response_model=List[BotResponse])
async def list_bots(
    skip: int = 0, 
    limit: int = 100, 
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    tenant_id = current_user.get("tenant_id")
    user_id = current_user.get("user_id")
    is_admin = "admin" in current_user.get("role", "")

    conv_sub = db.query(
        Conversation.bot_id.label("bot_id"),
        func.count(Conversation.id).label("count"),
        func.max(Conversation.updated_at).label("last_activity")
    ).group_by(Conversation.bot_id).subquery()

    # Authenticated unique users — label bot_id uniquely to avoid join ambiguity
    auth_users_sub = db.query(
        Conversation.bot_id.label("auth_bot_id"),
        func.count(func.distinct(Conversation.user_id)).label("auth_users")
    ).group_by(Conversation.bot_id).subquery()

    # Anonymous widget visitors — label bot_id uniquely to avoid join ambiguity
    anon_users_sub = db.query(
        Conversation.bot_id.label("anon_bot_id"),
        func.count(func.distinct(Conversation.session_id)).label("anon_users")
    ).filter(Conversation.user_id.is_(None)).group_by(Conversation.bot_id).subquery()

    ds_sub = db.query(DataSource.bot_id.label("ds_bot_id"), func.count(DataSource.id).label("count")).group_by(DataSource.bot_id).subquery()
    conn_sub = db.query(KnowledgeConnector.bot_id.label("conn_bot_id"), func.count(KnowledgeConnector.id).label("count")).group_by(KnowledgeConnector.bot_id).subquery()
    
    # Message Count Subquery (Phase 24 Optimization: Now enabled for dashboard cards)
    msg_sub = db.query(
        Conversation.bot_id.label("msg_bot_id"),
        func.count(Message.id).label("msg_count")
    ).join(Message, Conversation.id == Message.conversation_id
    ).group_by(Conversation.bot_id).subquery()

    query = db.query(
        Bot,
        func.coalesce(conv_sub.c.count, 0).label("conversation_count"),
        (func.coalesce(auth_users_sub.c.auth_users, 0) + func.coalesce(anon_users_sub.c.anon_users, 0)).label("unique_users"),
        (func.coalesce(ds_sub.c.count, 0) + func.coalesce(conn_sub.c.count, 0)).label("data_sources_count"),
        func.coalesce(msg_sub.c.msg_count, 0).label("total_messages")
    ).outerjoin(conv_sub, Bot.id == conv_sub.c.bot_id
    ).outerjoin(auth_users_sub, Bot.id == auth_users_sub.c.auth_bot_id
    ).outerjoin(anon_users_sub, Bot.id == anon_users_sub.c.anon_bot_id
    ).outerjoin(ds_sub, Bot.id == ds_sub.c.ds_bot_id
    ).outerjoin(conn_sub, Bot.id == conn_sub.c.conn_bot_id
    ).outerjoin(msg_sub, Bot.id == msg_sub.c.msg_bot_id
    ).filter(Bot.tenant_id == tenant_id)

    if not is_admin:
        query = query.join(BotPermission).filter(BotPermission.user_id == user_id)

    bots = query.offset(skip).limit(limit).all()
    
    result = []
    for bot, conv_count, unique_users, ds_count, total_msgs in bots:
        # Phase 24 Performance: Now returning real total_messages from subquery
        
        # Defensive ISO formatting (Phase 24)
        c_at = None
        if bot.created_at and hasattr(bot.created_at, "isoformat"):
            c_at = bot.created_at.isoformat() + 'Z'
            
        l_act = None
        if bot.last_activity and hasattr(bot.last_activity, "isoformat"):
            l_act = bot.last_activity.isoformat() + 'Z'
        
        result.append({
            "id": bot.id, "tenant_id": bot.tenant_id, "tenant_bot_index": bot.tenant_bot_index,
            "name": bot.name, "description": bot.description, "system_prompt": bot.system_prompt,
            "provider": bot.provider, "model_name": bot.model_name, "api_key": bot.api_key,
            "created_at": c_at,
            "conversation_count": conv_count or 0,
            "total_messages": total_msgs,
            "unique_users": unique_users or 0,
            "data_sources_count": ds_count or 0,
            "last_activity": l_act,
            "category": bot.category, "published_prompt_id": bot.published_prompt_id, 
            "popular_queries": [], # Phase 24: Disabled for performance.
            "is_public": bool(bot.is_public) if bot.is_public is not None else False,
            "voice_barge_in_enabled": bool(bot.voice_barge_in_enabled) if bot.voice_barge_in_enabled is not None else True,
            "voice_max_sentences": int(bot.voice_max_sentences) if bot.voice_max_sentences is not None else 3,
            "tts_provider": bot.tts_provider or "piper",
            "tts_voice_id": bot.tts_voice_id,
            "stt_vad_threshold": float(bot.stt_vad_threshold) if bot.stt_vad_threshold is not None else 0.5,
            "stt_vad_min_speech_ms": int(bot.stt_vad_min_speech_ms) if bot.stt_vad_min_speech_ms is not None else 250,
            "allowed_origins": bot.allowed_origins or [],
            "ab_test_enabled": bool(bot.ab_test_enabled),
            "variant_a_id": bot.variant_a_id,
            "variant_b_id": bot.variant_b_id,
            "variant_split": bot.variant_split or 0.5,
            "v2_mode": bool(bot.v2_mode),
            "vertical": bot.vertical or "general",
            "is_local_only": bool(bot.is_local_only),
        })
    result.sort(key=lambda x: x['last_activity'] or '0', reverse=True)
    return result


# ─── Bot Templates ────────────────────────────────────────────────────────────

@router.get("/templates")
async def list_templates(_: dict = Depends(get_current_user)):
    """Return the list of curated bot starter templates."""
    from templates import BOT_TEMPLATES
    return BOT_TEMPLATES


# User search moved to chat.py to match /api/users/search path


@router.get("/{bot_id}/data-sources")
async def list_bot_data_sources(
    bot_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all data sources (files/URLs) for a specific bot."""
    tenant_id = current_user.get("tenant_id")
    # Verify the bot belongs to this tenant
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == tenant_id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")

    sources = db.query(DataSource).filter(DataSource.bot_id == bot_id).order_by(DataSource.uploaded_at.desc()).limit(100).all()
    
    result = []
    for s in sources:
        up_at = None
        if s.uploaded_at and hasattr(s.uploaded_at, "isoformat"):
            up_at = s.uploaded_at.isoformat() + "Z"
            
        result.append({
            "id": s.id, "bot_id": s.bot_id, "source_type": s.source_type,
            "source_name": s.source_name, "status": s.status,
            "error_message": s.error_message,
            "uploaded_at": up_at,
        })
    return result

@router.get("/{bot_id}", response_model=BotResponse)
async def get_bot(bot_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == current_user.get("tenant_id")).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    if current_user.get("role") not in ["admin", "super_admin"]:
        permission = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == current_user.get("user_id")).first()
        if not permission: raise HTTPException(status_code=403, detail="Permission denied")
    return bot

@router.get("/{bot_id}/members")
async def get_bot_members(bot_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == current_user.get("tenant_id")).first()
    if not bot: raise HTTPException(status_code=404, detail="Bot not found")
    
    is_admin = "admin" in current_user.get("role", "")
    if not is_admin:
        perm = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == current_user.get("user_id")).first()
        if not perm or perm.role not in ["owner", "editor"]:
            raise HTTPException(status_code=403, detail="Permission denied")
            
    # Join with User to get names/emails
    members = db.query(BotPermission, User).join(User, BotPermission.user_id == User.id).filter(BotPermission.bot_id == bot_id).all()
    
    return [
        {
            "user_id": p.user_id,
            "bot_role": p.role,
            "name": u.name,
            "email": u.email,
            "global_role": u.role
        } for p, u in members
    ]

@router.post("/{bot_id}/members")
async def add_bot_member(bot_id: int, payload: BotMemberAdd, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == current_user.get("tenant_id")).first()
    if not bot: raise HTTPException(status_code=404, detail="Bot not found")
    
    is_admin = "admin" in current_user.get("role", "")
    if not is_admin:
        perm = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == current_user.get("user_id")).first()
        if not perm or perm.role != "owner":
            raise HTTPException(status_code=403, detail="Only owners can add members")
            
    # Verify user belongs to tenant
    from database.models import User
    target_user = db.query(User).filter(User.id == payload.user_id, User.tenant_id == current_user.get("tenant_id")).first()
    if not target_user: raise HTTPException(status_code=404, detail="User not found in tenant")
    
    existing_perm = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == payload.user_id).first()
    if existing_perm: raise HTTPException(status_code=400, detail="User already has access, update their role instead")
    
    new_perm = BotPermission(bot_id=bot_id, user_id=payload.user_id, role=payload.role)
    db.add(new_perm)
    db.commit()
    return {"message": "Member added"}

@router.put("/{bot_id}/members/{user_id}/role")
async def update_bot_member_role(bot_id: int, user_id: int, payload: BotMemberUpdate, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == current_user.get("tenant_id")).first()
    if not bot: raise HTTPException(status_code=404, detail="Bot not found")

    is_admin = "admin" in current_user.get("role", "")
    if not is_admin:
        perm = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == current_user.get("user_id")).first()
        if not perm or perm.role != "owner":
            raise HTTPException(status_code=403, detail="Only owners can update member roles")
            
    target_perm = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == user_id).first()
    if not target_perm: raise HTTPException(status_code=404, detail="Member not found")
    
    target_perm.role = payload.role
    db.commit()
    return {"message": "Member role updated"}

@router.delete("/{bot_id}/members/{user_id}")
async def remove_bot_member(bot_id: int, user_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == current_user.get("tenant_id")).first()
    if not bot: raise HTTPException(status_code=404, detail="Bot not found")

    is_admin = "admin" in current_user.get("role", "")
    if not is_admin:
        perm = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == current_user.get("user_id")).first()
        if not perm or perm.role != "owner":
            raise HTTPException(status_code=403, detail="Only owners can remove members")
            
    if user_id == current_user.get("user_id") and not is_admin:
        raise HTTPException(status_code=400, detail="Cannot remove yourself")
            
    target_perm = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == user_id).first()
    if not target_perm: raise HTTPException(status_code=404, detail="Member not found")
    
    db.delete(target_perm)
    db.commit()
    return {"message": "Member removed"}

@router.patch("/{bot_id}", response_model=BotResponse)
async def update_bot(bot_id: int, bot_update: BotUpdate, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == current_user.get("tenant_id")).first()
    if not bot: raise HTTPException(status_code=404, detail="Bot not found")
    
    is_admin = "admin" in current_user.get("role", "")
    if not is_admin:
        perm = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == current_user.get("user_id")).first()
        if not perm or perm.role not in ["owner", "editor"]:
            raise HTTPException(status_code=403, detail="Only owners and editors can modify bot settings")
    
    update_data = bot_update.model_dump(exclude_unset=True)
    
    # Phase 24 Security: Detect and skip masked API keys during update
    if "api_key" in update_data and update_data["api_key"]:
        val = update_data["api_key"]
        if "..." in val or (len(val) == 8 and val.count("*") == 8):
            logger.info(f"[update_bot] Skipping api_key update for bot {bot_id} (Masked value received)")
            del update_data["api_key"]

    if "name" in update_data and update_data["name"] != bot.name:
        if db.query(Bot).filter(Bot.tenant_id == current_user.get("tenant_id"), Bot.name == update_data["name"]).first():
            raise HTTPException(status_code=400, detail="Name already exists")
    
    if "system_prompt" in update_data and update_data["system_prompt"] != bot.system_prompt:
        db.add(BotPromptVersion(bot_id=bot.id, prompt_text=update_data["system_prompt"], version_label=f"Auto-save {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}"))

    for field, value in update_data.items(): setattr(bot, field, value)
    db.commit(); db.refresh(bot)
    
    log_audit_event(
        db,
        tenant_id=current_user["tenant_id"],
        user_id=current_user["user_id"],
        action="UPDATE_BOT",
        resource_type="bot",
        resource_id=str(bot.id),
        metadata=update_data
    )
    
    return bot

@router.delete("/{bot_id}")
async def delete_bot(bot_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == current_user.get("tenant_id")).first()
    if not bot: raise HTTPException(status_code=404, detail="Bot not found")
    
    is_admin = "admin" in current_user.get("role", "")
    if not is_admin:
        # Only true owners or tenant admins can hard delete
        perm = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == current_user.get("user_id")).first()
        if not perm or perm.role != "owner":
            raise HTTPException(status_code=403, detail="Only owners and admins can delete bots")
    
    # Phase 101: Tombstone Pattern (Verifiable Erasure)
    log_audit_event(
        db,
        tenant_id=current_user["tenant_id"],
        user_id=current_user["user_id"],
        action="TOMBSTONE_CREATED",
        resource_type="bot",
        resource_id=str(bot.id),
        metadata={"bot_name": bot.name, "reason": "Hard-delete requested"}
    )

    rag_cleanup_ok = False
    destruction_proof = None
    try:
        assistant_id = f"tenant_{current_user.get('tenant_id')}_bot{bot.tenant_bot_index}"
        with httpx.Client(timeout=10.0) as client:
            resp = client.delete(
                f"{RAG_SERVICE_URL}/delete_bot_data", 
                params={"tenant_id": assistant_id}, 
                headers={"X-API-Key": RAG_API_KEY}
            )
            if resp.status_code in (200, 204):
                rag_cleanup_ok = True
                destruction_proof = resp.json().get("destruction_proof")
            else:
                logger.warning(f"RAG cleanup returned {resp.status_code} for bot {bot_id}")
    except Exception as e:
        logger.error(f"RAG vector cleanup failed for bot {bot_id}: {e}")

    if rag_cleanup_ok:
        log_audit_event(
            db,
            tenant_id=current_user["tenant_id"],
            user_id=current_user["user_id"],
            action="TOMBSTONE_FINALIZED",
            resource_type="bot",
            resource_id=str(bot.id),
            metadata={"destruction_proof": destruction_proof}
        )
    else:
        log_audit_event(
            db,
            tenant_id=current_user["tenant_id"],
            user_id=current_user["user_id"],
            action="TOMBSTONE_ERROR",
            resource_type="bot",
            resource_id=str(bot.id),
            metadata={"error": "Vector hard-delete failed"}
        )

    db.delete(bot); db.commit()
    log_audit_event(db, tenant_id=current_user.get("tenant_id"), user_id=current_user.get("user_id"), action="DELETE_BOT", resource_type="bot", resource_id=str(bot_id), metadata={"name": bot.name})
    
    result = {"message": "Bot deleted"}
    if not rag_cleanup_ok:
        result["rag_cleanup_warning"] = "Vector data may not be fully removed. Check RAG service logs."
    return result


@router.get("/{bot_id}/permissions", response_model=List[BotPermissionResponse])
async def get_bot_permissions(bot_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    is_admin = "admin" in current_user.get("role", "")
    if not is_admin:
        owner_perm = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == current_user.get("user_id"), BotPermission.role == "owner").first()
        if not owner_perm: raise HTTPException(status_code=403, detail="Unauthorized")
    
    # Join with User table to get name and email
    perms = db.query(
        BotPermission.id,
        BotPermission.bot_id,
        BotPermission.user_id,
        User.name.label("user_name"),
        User.email.label("user_email"),
        BotPermission.role,
        BotPermission.created_at
    ).join(User, BotPermission.user_id == User.id).filter(BotPermission.bot_id == bot_id).all()
    
    return perms

@router.post("/{bot_id}/permissions", response_model=BotPermissionResponse)
async def add_bot_permission(bot_id: int, perm: BotPermissionCreate, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    is_admin = "admin" in current_user.get("role", "")
    if not is_admin and not db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == current_user.get("user_id"), BotPermission.role == "owner").first():
        raise HTTPException(status_code=403, detail="Unauthorized")

    existing = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == perm.user_id).first()
    if existing:
        existing.role = perm.role; db.commit(); db.refresh(existing); return existing
    db_perm = BotPermission(bot_id=bot_id, user_id=perm.user_id, role=perm.role); db.add(db_perm); db.commit(); db.refresh(db_perm)
    
    log_audit_event(
        db,
        tenant_id=current_user["tenant_id"],
        user_id=current_user["user_id"],
        action="ADD_BOT_PERMISSION",
        resource_type="bot",
        resource_id=str(bot_id),
        metadata={"target_user_id": perm.user_id, "role": perm.role}
    )
    
    return db_perm

@router.delete("/{bot_id}/permissions/{permission_id}")
async def delete_bot_permission(bot_id: int, permission_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    # Verify owner/admin
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == current_user.get("tenant_id")).first()
    if not bot: raise HTTPException(status_code=404, detail="Bot not found")
    
    is_admin = "admin" in current_user.get("role", "")
    if not is_admin:
        owner_perm = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == current_user.get("user_id"), BotPermission.role == 'owner').first()
        if not owner_perm: raise HTTPException(status_code=403, detail="Only owners or admins can remove permissions")

    perm = db.query(BotPermission).filter(BotPermission.id == permission_id, BotPermission.bot_id == bot_id).first()
    if not perm: raise HTTPException(status_code=404, detail="Permission not found")
    
    db.delete(perm)
    db.commit()
    
    log_audit_event(
        db,
        tenant_id=current_user["tenant_id"],
        user_id=current_user["user_id"],
        action="REMOVE_BOT_PERMISSION",
        resource_type="bot",
        resource_id=str(bot_id),
        metadata={"removed_user_id": perm.user_id}
    )
    
    return {"status": "ok"}

@router.post("/{bot_id}/invite")
async def invite_user(bot_id: int, req: InviteRequest, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Invite a new user to the tenant and grant them permissions to this bot."""
    tenant_id = current_user.get("tenant_id")
    
    # 1. Verify caller has permission to manage this bot
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == tenant_id).first()
    if not bot: raise HTTPException(status_code=404, detail="Bot not found")
    
    is_admin = "admin" in current_user.get("role", "")
    if not is_admin:
        owner_perm = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == current_user.get("user_id"), BotPermission.role == 'owner').first()
        if not owner_perm: raise HTTPException(status_code=403, detail="Only owners or admins can invite users to this bot")

    # 2. Check if user already exists
    user = db.query(User).filter(User.email == req.email).first()
    
    if user:
        if user.tenant_id != tenant_id:
            raise HTTPException(status_code=400, detail="User belongs to another tenant")
    else:
        # Create new placeholder user
        import bcrypt
        import secrets
        temp_pass = secrets.token_urlsafe(12)
        hashed = bcrypt.hashpw(temp_pass.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        user = User(
            tenant_id=tenant_id,
            email=req.email,
            name=req.email.split('@')[0],
            password_hash=hashed,
            role="user", # Default to standard user
            is_active=1
        )
        db.add(user)
        db.flush() 
        logger.info(f"INVITE: User {req.email} created with temp password: {temp_pass}")

    # 3. Grant permission
    existing_perm = db.query(BotPermission).filter(BotPermission.bot_id == bot_id, BotPermission.user_id == user.id).first()
    if existing_perm:
        existing_perm.role = req.role
    else:
        new_perm = BotPermission(bot_id=bot_id, user_id=user.id, role=req.role)
        db.add(new_perm)
    
    db.commit()
    res = {"status": "ok", "user": {"id": user.id, "email": user.email, "name": user.name}}
    if 'temp_pass' in locals():
        res["temp_password"] = temp_pass
    return res


@router.get("/{bot_id}/conversations")
async def get_bot_conversations(
    bot_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Return all conversations for a specific bot, ordered by most recent first."""
    tenant_id = current_user.get("tenant_id")
    user_id = current_user.get("user_id")
    is_admin = "admin" in current_user.get("role", "")

    # Verify the bot belongs to this tenant
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == tenant_id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")

    # Non-admins must have explicit permission on this bot
    if not is_admin:
        perm = db.query(BotPermission).filter(
            BotPermission.bot_id == bot_id,
            BotPermission.user_id == user_id
        ).first()
        if not perm:
            raise HTTPException(status_code=403, detail="Permission denied")

    # Fetch conversations with message counts (Phase 24: capped at 100 for performance)
    conversations = (
        db.query(Conversation)
        .filter(Conversation.bot_id == bot_id, Conversation.tenant_id == tenant_id)
        .order_by(Conversation.updated_at.desc())
        .limit(100)
        .all()
    )

    if not conversations:
        return []

    # Efficiently fetch message counts for these 100 conversations
    conv_ids = [c.id for c in conversations]
    msg_counts = dict(
        db.query(Message.conversation_id, func.count(Message.id))
        .filter(Message.conversation_id.in_(conv_ids))
        .group_by(Message.conversation_id)
        .all()
    )

    result = []
    for conv in conversations:
        count = msg_counts.get(conv.id, 0)
        
        c_at = None
        if conv.created_at and hasattr(conv.created_at, "isoformat"):
            c_at = conv.created_at.isoformat() + "Z"
            
        u_at = None
        if conv.updated_at and hasattr(conv.updated_at, "isoformat"):
            u_at = conv.updated_at.isoformat() + "Z"

        result.append({
            "id": conv.id,
            "bot_id": conv.bot_id,
            "tenant_id": tenant_id,
            "user_id": conv.user_id,
            "bot_name": bot.name,
            "title": conv.title or f"Conversation {conv.id}",
            "message_count": count,
            "created_at": c_at,
            "updated_at": u_at,
            "messages": [], # Frontend expects this or it might crash/filter
            "user_feedback": None
        })

    return result


@router.get("/{bot_id}/history", response_model=List[BotPromptVersionResponse])
async def get_bot_prompt_history(
    bot_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return all prompt versions for a bot, newest first."""
    tenant_id = current_user.get("tenant_id")
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == tenant_id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    versions = (
        db.query(BotPromptVersion)
        .filter(BotPromptVersion.bot_id == bot_id)
        .order_by(BotPromptVersion.created_at.desc())
        .limit(50)
        .all()
    )
    return versions


@router.post("/{bot_id}/publish/{version_id}")
async def publish_prompt_version(
    bot_id: int,
    version_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Publish a specific prompt version — marks it active and updates bot.published_prompt_id."""
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == current_user["tenant_id"]).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    version = db.query(BotPromptVersion).filter(BotPromptVersion.id == version_id, BotPromptVersion.bot_id == bot_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    # Unpublish all other versions for this bot
    db.query(BotPromptVersion).filter(BotPromptVersion.bot_id == bot_id).update({"is_published": False})
    version.is_published = True
    bot.system_prompt = version.prompt_text
    bot.published_prompt_id = version.id
    db.commit()
    
    log_audit_event(
        db,
        tenant_id=current_user["tenant_id"],
        user_id=current_user["user_id"],
        action="PUBLISH_PROMPT_VERSION",
        resource_type="bot",
        resource_id=str(bot_id),
        metadata={"version_id": version_id, "prompt_preview": version.prompt_text[:100] + "..."}
    )
    
    return {"status": "published", "version_id": version_id, "bot_id": bot_id}
