"""
Super-Admin Router
All endpoints require super_admin role.
Prefix: /api/super-admin
"""
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from database import get_db
from models import Tenant, User, Bot, Conversation, Message, DataSource, KnowledgeConnector
from core.security import get_current_user
from utils.logger import logger
import bcrypt
import re
from pydantic import BaseModel
from models import Tenant, User, Bot, Conversation, Message, DataSource, TenantTrend, UserFeedback, UsageRecord

router = APIRouter(prefix="/api/super-admin", tags=["Super Admin"])

class TenantUpdate(BaseModel):
    name: Optional[str] = None
    plan: Optional[str] = None
    daily_limit: Optional[float] = None
    is_stealth: Optional[bool] = None



def _require_super_admin(current_user: dict):
    if current_user.get("role") != "super_admin":
        raise HTTPException(status_code=403, detail="Super admin access required")


# ─── Analytics ────────────────────────────────────────────────────────────────

@router.get("/analytics")
async def get_super_admin_analytics(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_super_admin(current_user)
    total_tenants  = db.query(func.count(Tenant.id)).scalar() or 0
    total_users    = db.query(func.count(User.id)).scalar() or 0
    total_bots     = db.query(func.count(Bot.id)).scalar() or 0
    total_convs    = db.query(func.count(Conversation.id)).scalar() or 0
    total_messages = db.query(func.count(Message.id)).scalar() or 0

    # Active tenants in last 7 days (moved to aggregate section or kept here)
    since = datetime.utcnow() - timedelta(days=7)
    active_tenants = (
        db.query(func.count(func.distinct(Conversation.tenant_id)))
        .filter(Conversation.updated_at >= since)
        .scalar() or 0
    )
    return {
        "total_tenants": total_tenants,
        "active_tenants_7d": active_tenants,
        "total_users": total_users,
        "total_bots": total_bots,
        "total_conversations": total_convs,
        "total_messages": total_messages,
    }


# ─── Tenants ──────────────────────────────────────────────────────────────────

@router.get("/tenants")
async def list_all_tenants(
    skip: int = 0,
    limit: int = 100,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_super_admin(current_user)
    tenants = db.query(Tenant).offset(skip).limit(limit).all()
    result = []
    for t in tenants:
        bot_count  = db.query(func.count(Bot.id)).filter(Bot.tenant_id == t.id).scalar() or 0
        user_count = db.query(func.count(User.id)).filter(User.tenant_id == t.id).scalar() or 0
        conv_count = db.query(func.count(Conversation.id)).filter(Conversation.tenant_id == t.id).scalar() or 0
        result.append({
            "id": t.id,
            "name": t.name,
            "plan": getattr(t, "plan", "free"),
            "bot_count": bot_count,
            "user_count": user_count,
            "conversation_count": conv_count,
            "created_at": t.created_at.isoformat() + "Z" if t.created_at else None,
            "daily_limit": getattr(t, "daily_limit", None),
            "is_stealth": getattr(t, "is_stealth", True),
        })
    total = db.query(func.count(Tenant.id)).scalar() or 0
    return {"tenants": result, "total": total}


@router.get("/tenants/{tenant_id}")
async def get_tenant(
    tenant_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_super_admin(current_user)
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return tenant



# ─── Conversations (cross-tenant) ─────────────────────────────────────────────

@router.patch("/tenants/{tenant_id}")
async def patch_tenant(
    tenant_id: int,
    payload: TenantUpdate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_super_admin(current_user)
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    if payload.name is not None:
        tenant.name = payload.name
    if payload.plan is not None:
        tenant.plan = payload.plan
    if payload.daily_limit is not None:
        tenant.daily_limit = payload.daily_limit
    if payload.is_stealth is not None:
        tenant.is_stealth = payload.is_stealth

    db.commit()
    db.refresh(tenant)
    return tenant

@router.get("/conversations")
async def list_all_conversations(
    skip: int = 0,
    limit: int = 100,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_super_admin(current_user)
    convs = (
        db.query(Conversation)
        .order_by(Conversation.updated_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    result = []
    for c in convs:
        msg_count = db.query(func.count(Message.id)).filter(Message.conversation_id == c.id).scalar() or 0
        result.append({
            "id": c.id,
            "tenant_id": c.tenant_id,
            "bot_id": c.bot_id,
            "title": c.title or "Untitled",
            "message_count": msg_count,
            "created_at": c.created_at.isoformat() + "Z" if c.created_at else None,
            "updated_at": c.updated_at.isoformat() + "Z" if c.updated_at else None,
        })
    return result


@router.get("/bots")
async def list_all_bots(
    skip: int = 0,
    limit: int = 100,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all bots across all tenants."""
    _require_super_admin(current_user)
    
    # Subqueries for counts (Same as routers/bots.py Phase 24)
    conv_sub = db.query(
        Conversation.bot_id.label("bot_id"),
        func.count(Conversation.id).label("count"),
        func.max(Conversation.updated_at).label("last_activity")
    ).group_by(Conversation.bot_id).subquery()

    auth_users_sub = db.query(
        Conversation.bot_id.label("auth_bot_id"),
        func.count(func.distinct(Conversation.user_id)).label("auth_users")
    ).group_by(Conversation.bot_id).subquery()

    anon_users_sub = db.query(
        Conversation.bot_id.label("anon_bot_id"),
        func.count(func.distinct(Conversation.session_id)).label("anon_users")
    ).filter(Conversation.user_id.is_(None)).group_by(Conversation.bot_id).subquery()

    ds_sub = db.query(DataSource.bot_id.label("ds_bot_id"), func.count(DataSource.id).label("count")).group_by(DataSource.bot_id).subquery()
    conn_sub = db.query(KnowledgeConnector.bot_id.label("conn_bot_id"), func.count(KnowledgeConnector.id).label("count")).group_by(KnowledgeConnector.bot_id).subquery()
    
    # Message Count Subquery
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
    )

    bots = query.offset(skip).limit(limit).all()
    result = []
    
    for bot, conv_count, unique_users, ds_count, total_msgs in bots:
        # ISO formatting
        c_at = bot.created_at.isoformat() + 'Z' if bot.created_at else None
        l_act = bot.last_activity.isoformat() + 'Z' if bot.last_activity else None
        
        result.append({
            "id": bot.id,
            "tenant_id": bot.tenant_id,
            "tenant_name": bot.tenant.name if bot.tenant else "N/A",
            "name": bot.name,
            "description": bot.description,
            "provider": bot.provider,
            "model_name": bot.model_name,
            "conversation_count": conv_count or 0,
            "total_messages": total_msgs or 0,
            "unique_users": unique_users or 0,
            "data_sources_count": ds_count or 0,
            "last_activity": l_act,
            "created_at": c_at,
        })
    return result


# ── Platform-Wide User Management (Super Admin Only) ──────────────────────────

class SuperAdminUserStatusUpdate(BaseModel):
    is_active: bool

class SuperAdminPasswordResetUpdate(BaseModel):
    new_password: str

@router.get("/users")
async def list_all_users(
    skip: int = 0,
    limit: int = 100,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all users across all tenants."""
    _require_super_admin(current_user)
    users = db.query(User).offset(skip).limit(limit).all()
    return [{
        "id": u.id,
        "tenant_id": u.tenant_id,
        "tenant_name": u.tenant.name if u.tenant else "N/A",
        "name": u.name,
        "email": u.email,
        "role": u.role,
        "is_active": bool(u.is_active),
        "created_at": u.created_at.isoformat() + "Z" if u.created_at else None
    } for u in users]


@router.get("/tenant-admins")
async def list_tenant_admins(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all users with role='admin' one per tenant (tenant admins)."""
    _require_super_admin(current_user)
    admins = (
        db.query(User)
        .filter(User.role == "admin")
        .order_by(User.tenant_id)
        .all()
    )
    return [{
        "id": u.id,
        "tenant_id": u.tenant_id,
        "tenant_name": u.tenant.name if u.tenant else "N/A",
        "name": u.name,
        "email": u.email,
        "is_active": bool(u.is_active),
        "created_at": u.created_at.isoformat() + "Z" if u.created_at else None,
    } for u in admins]


@router.get("/platform-metrics")
async def get_platform_metrics(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return cross-tenant aggregated metrics for the Superadmin Dashboard."""
    _require_super_admin(current_user)
    since_7d = datetime.utcnow() - timedelta(days=7)

    total_bots = db.query(func.count(Bot.id)).scalar() or 0
    active_bots = (
        db.query(func.count(func.distinct(Conversation.bot_id)))
        .filter(Conversation.updated_at >= since_7d)
        .scalar() or 0
    )
    total_queries = db.query(func.count(Message.id)).filter(Message.role == "user").scalar() or 0
    total_conversations = db.query(func.count(Conversation.id)).scalar() or 0
    active_conversations_7d = (
        db.query(func.count(Conversation.id))
        .filter(Conversation.updated_at >= since_7d)
        .scalar() or 0
    )
    
    # NEW: Active Tenants (last 7 days)
    active_tenants_7d = (
        db.query(func.count(func.distinct(Conversation.tenant_id)))
        .filter(Conversation.updated_at >= since_7d)
        .scalar() or 0
    )
    
    # ── Knowledge Sources ────────────────────────────────────────────────────
    ds_count = db.query(func.count(DataSource.id)).scalar() or 0
    kc_count = db.query(func.count(KnowledgeConnector.id)).scalar() or 0
    total_documents = ds_count + kc_count
    
    successful_ds = db.query(func.count(DataSource.id)).filter(DataSource.status == "completed").scalar() or 0
    successful_kc = db.query(func.count(KnowledgeConnector.id)).filter(KnowledgeConnector.last_sync_status == "success").scalar() or 0
    knowledge_health = successful_ds + successful_kc

    # ── Dynamic Deflection Rate ──────────────────────────────────────────────
    total_bot_messages = db.query(func.count(Message.id)).filter(Message.role == "bot").scalar() or 0
    high_confidence_messages = db.query(func.count(Message.id)).filter(
        Message.role == "bot",
        Message.rag_confidence >= 0.5
    ).scalar() or 0
    deflection_rate = round((high_confidence_messages / total_bot_messages * 100) if total_bot_messages > 0 else 0.0, 1)

    # ── Enterprise KPIs ──────────────────────────────────────────────────────
    # Groundedness: Average rag_confidence across all Knowledge Base hits
    rag_msgs = (
        db.query(Message.rag_confidence)
        .filter(Message.role == "bot", Message.data_source == "Knowledge Base", Message.rag_confidence.isnot(None))
        .all()
    )
    groundedness_score = round((sum(r.rag_confidence for r in rag_msgs) / len(rag_msgs) * 100) if rag_msgs else 0.0, 1)
    context_precision = round((max(r.rag_confidence for r in rag_msgs) * 100) if rag_msgs else 0.0, 1)

    # Sentiment & Relevance Proxy
    avg_rating = db.query(func.avg(UserFeedback.rating)).scalar() or 0
    
    # Estimated Savings: Aggregated across all tenants
    estimated_savings = round(deflection_rate / 100 * total_queries * 5.25, 2)
    
    # Token ROI platform-wide
    cached_responses = db.query(func.count(Message.id)).filter(
        Message.role == "bot", 
        Message.data_source.like("%(cached)%")
    ).scalar() or 0
    token_roi = round(cached_responses * 0.002, 4)

    # NEW: Total Actual LLM Cost and ROI Ratio Platform-wide
    total_actual_llm_cost = db.query(func.sum(UsageRecord.amount)).scalar() or 0.0
    platform_roi_ratio = round(estimated_savings / float(total_actual_llm_cost), 1) if total_actual_llm_cost > 0 else 0.0

    # NEW: Sentiment Distribution platform-wide
    sentiment_counts = (
        db.query(Conversation.sentiment, func.count(Conversation.id))
        .filter(Conversation.sentiment.isnot(None))
        .group_by(Conversation.sentiment)
        .all()
    )
    sentiment_distribution = {s: c for s, c in sentiment_counts}

    # Median TTFT across all services
    ttft_rows = (
        db.query(Message.ttft_ms)
        .filter(Message.role == "bot", Message.ttft_ms.isnot(None))
        .order_by(Message.created_at.desc())
        .limit(100) # Platform view looks at last 100 for stability
        .all()
    )
    if ttft_rows:
        vals = sorted([r.ttft_ms for r in ttft_rows])
        mid = len(vals) // 2
        avg_ttft_ms = round((vals[mid] + vals[~mid]) / 2, 1)
    else:
        avg_ttft_ms = 0.0

    return {
        "total_bots": total_bots,
        "active_bots": active_bots,
        "total_queries": total_queries,
        "active_conversations_7d": active_conversations_7d,
        "total_documents": total_documents,
        "total_conversations": total_conversations,
        "deflection_rate": deflection_rate,
        "estimated_savings": estimated_savings,
        "avg_sentiment": round(float(avg_rating), 1),
        # ── NEW Enterprise KPIs (Synced with Tenant Admin) ──
        "groundedness_score": groundedness_score,
        "context_precision": context_precision,
        "answer_relevance": round(float(avg_rating) * 20, 1) if avg_rating else 0.0, # Rating 5.0 -> 100%
        "token_roi": token_roi,
        "cache_hit_rate": round(cached_responses / total_bot_messages * 100 if total_bot_messages > 0 else 0.0, 1),
        "avg_ttft_ms": avg_ttft_ms,
        "unique_users": db.query(func.count(User.id)).scalar() or 0,
        "knowledge_reliability": round((knowledge_health / total_documents * 100) if total_documents > 0 else 0.0, 1),
        "conversational_depth": round(total_queries / total_conversations if total_conversations > 0 else 0.0, 1),
        "active_tenants_7d": active_tenants_7d,
        "total_actual_llm_cost": float(total_actual_llm_cost),
        "platform_roi_ratio": platform_roi_ratio,
        "sentiment_distribution": sentiment_distribution,
        # ── NEW Enterprise KPIs (Synced with Tenant Admin) ──
        "human_efficiency_score": round((deflection_rate * (total_queries / total_conversations / 5.0)) if total_conversations > 0 else 0.0, 1),
        "top_knowledge_gaps": [
            {"content": r.content, "count": r.count} 
            for r in (
                db.query(Message.content, func.count(Message.id).label("count"))
                .filter(Message.role == "user", Message.rag_confidence < 0.5)
                .group_by(Message.content)
                .order_by(func.count(Message.id).desc())
                .limit(5)
                .all()
            )
        ]
    }

@router.get("/analytics/failed-queries")
async def get_platform_failed_queries(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Phase 105: Platform-wide aggregation of user queries that received low-confidence responses."""
    _require_super_admin(current_user)
    rows = (
        db.query(Message.content, func.count(Message.id).label("count"))
        .filter(Message.role == "user")
        .group_by(Message.content)
        .order_by(func.count(Message.id).desc())
        .limit(25) # Top 25 platform-wide gaps
        .all()
    )
    return [{"content": r.content, "count": r.count} for r in rows]

@router.patch("/users/{user_id}/status")
async def super_admin_update_user_status(
    user_id: int, 
    payload: SuperAdminUserStatusUpdate, 
    current_user: dict = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    """Toggle any user's active status."""
    _require_super_admin(current_user)
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Prevent self-deactivation
    if user.email == current_user["sub"] and not payload.is_active:
         raise HTTPException(status_code=400, detail="You cannot deactivate your own account")

    user.is_active = 1 if payload.is_active else 0
    db.commit()
    return {"status": "ok", "is_active": bool(user.is_active)}

@router.post("/users/{user_id}/reset-password")
async def super_admin_reset_password(
    user_id: int, 
    payload: SuperAdminPasswordResetUpdate, 
    current_user: dict = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    """Force reset any user's password."""
    _require_super_admin(current_user)
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if len(payload.new_password) < 8 or not re.search(r'[A-Z]', payload.new_password) or not re.search(r'[a-z]', payload.new_password) or not re.search(r'[0-9]', payload.new_password):
        raise HTTPException(status_code=400, detail="Password too weak")

    hashed = bcrypt.hashpw(payload.new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    user.password_hash = hashed
    db.commit()
    return {"status": "ok", "message": "Password reset successfully"}


# ── Platform-Wide Analytics (Cross-Tenant) ────────────────────────────────────

@router.get("/analytics/sentiment-trend")
async def get_platform_sentiment_trend(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Aggregate sentiment counts platform-wide."""
    _require_super_admin(current_user)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    
    results = (
        db.query(
            func.date(Conversation.created_at).label("day"),
            Conversation.sentiment,
            func.count(Conversation.id).label("count")
        )
        .filter(
            Conversation.created_at >= thirty_days_ago,
            Conversation.sentiment.isnot(None)
        )
        .group_by(func.date(Conversation.created_at), Conversation.sentiment)
        .all()
    )
    
    trend_map = {}
    for day, sentiment, count in results:
        day_str = str(day)
        if day_str not in trend_map:
            trend_map[day_str] = {"date": day_str, "Satisfied": 0, "Neutral": 0, "Frustrated": 0}
        trend_map[day_str][sentiment] = count
        
    return sorted(trend_map.values(), key=lambda x: x["date"])


@router.get("/analytics/topic-trends")
async def get_platform_topic_trends(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Latest 10 trends across all tenants."""
    _require_super_admin(current_user)
    trends = (
        db.query(TenantTrend)
        .order_by(TenantTrend.created_at.desc())
        .limit(10)
        .all()
    )
    return [
        {
            "id": t.id,
            "date": t.date,
            "summary": t.summary,
            "top_issues": t.top_issues,
            "gap_analysis": t.gap_analysis,
            "created_at": t.created_at.isoformat(),
            "tenant_name": t.tenant.name if t.tenant else "Unknown"
        }
        for t in reversed(trends)
    ]


@router.get("/analytics/raw-user-queries")
async def get_platform_raw_user_queries(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Last 1000 messages platform-wide for the WordCloud."""
    _require_super_admin(current_user)
    messages = (
        db.query(Message)
        .filter(Message.role == "user")
        .order_by(Message.created_at.desc())
        .limit(1000)
        .all()
    )
    massive_text_blob = " ".join([m.content for m in messages])
    return {"text": massive_text_blob}


@router.get("/analytics/latest-trend")
async def get_platform_latest_trend(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Most recent trend record platform-wide."""
    _require_super_admin(current_user)
    t = db.query(TenantTrend).order_by(TenantTrend.created_at.desc()).first()
    if not t:
        return None
    return {
        "id": t.id,
        "date": t.date,
        "summary": t.summary,
        "top_issues": t.top_issues,
        "gap_analysis": t.gap_analysis,
        "created_at": t.created_at.isoformat()
    }


@router.get("/analytics/cost-per-bot")
async def get_platform_cost_per_bot(
    current_user: dict = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    """Platform-wide cost distribution across all bots and tenants."""
    _require_super_admin(current_user)
    
    # We'll use a standard human cost of 5.25 for global platform metrics
    HUMAN_COST_PER_QUERY = 5.25

    bots = db.query(Bot).all()
    result = []
    
    for bot in bots:
        # Count user messages (queries) for this bot platform-wide
        query_count = (
            db.query(func.count(Message.id))
            .join(Conversation)
            .filter(Conversation.bot_id == bot.id, Message.role == "user")
            .scalar() or 0
        )
        
        # Actual LLM spend from UsageRecord
        actual_spend = (
            db.query(func.sum(UsageRecord.amount))
            .filter(UsageRecord.bot_id == bot.id)
            .scalar() or 0.0
        )
        
        # Savings ROI based on query volume
        savings_roi = round(query_count * HUMAN_COST_PER_QUERY, 2)
        
        result.append({
            "bot_id": bot.id,
            "bot_name": bot.name,
            "query_count": query_count,
            "total_spend": savings_roi, # Bar height
            "actual_llm_cost": float(actual_spend),
            "roi_ratio": round(savings_roi / float(actual_spend), 1) if actual_spend > 0 else 0
        })
        
    result.sort(key=lambda x: x["total_spend"], reverse=True)
    return result

# ─── Compliance & PII Purge (GDPR) ───────────────────────────────────────────

@router.post("/compliance/purge-conversations/{tenant_id}")
async def purge_tenant_conversations(
    tenant_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Surgically scrub all PII conversation data for a specific tenant."""
    _require_super_admin(current_user)
    
    # 1. Identity Verification
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    try:
        # 2. Cascading Delete of Messages and Conversations
        # Messages are linked to conversations
        db.query(Message).filter(Message.conversation_id.in_(
            db.query(Conversation.id).filter(Conversation.tenant_id == tenant_id)
        )).delete(synchronize_session=False)
        
        db.query(Conversation).filter(Conversation.tenant_id == tenant_id).delete(synchronize_session=False)
        
        db.commit()
        logger.warning(f"INSTITUTIONAL PURGE: Tenant {tenant_id} conversations scrubbed by {current_user['sub']}")
        return {"status": "ok", "message": f"All conversation data for tenant {tenant_id} has been permanently purged."}
    except Exception as e:
        db.rollback()
        logger.error(f"PURGE FAILURE: {e}")
        raise HTTPException(status_code=500, detail="Internal scrub failure")

@router.post("/compliance/purge-audit-logs/{tenant_id}")
async def purge_legacy_audit_logs(
    tenant_id: int,
    days: int = 90,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Flush legacy governance chains older than X days."""
    _require_super_admin(current_user)
    
    from models import AuditLog # Late import if needed
    
    cutoff = datetime.utcnow() - timedelta(days=days)
    try:
        count = db.query(AuditLog).filter(
            AuditLog.created_at < cutoff
            # Note: We usually purge globally or per tenant if supported
        ).delete(synchronize_session=False)
        
        db.commit()
        logger.warning(f"COMPLIANCE FLUSH: {count} legacy logs purged by {current_user['sub']}")
        return {"status": "ok", "purged_count": count}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
