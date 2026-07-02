from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
from models import Message, Conversation, Tenant, User
from core.security import get_current_user
from typing import List, Dict, Any
from datetime import datetime, timedelta

router = APIRouter(prefix="/api/superadmin/analytics", tags=["Enterprise Analytics"])

@router.get("/quality-trends")
async def get_quality_trends(
    days: int = 30,
    bot_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Enterprise Phase: Analytics Hub.
    Visualizes the 'groundedness' and 'relevance' scores from RAGAS-Lite.
    """
    if current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Forbidden")

    # Filter messages for the requested tenant and time window
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Query for average scores grouped by day
    # Note: Using SQLite-friendly date formatting for local verification; 
    # in prod would use func.date_truncate for Postgres.
    query = (
        db.query(
            func.strftime("%Y-%m-%d", Message.created_at).label("date"),
            func.avg(Message.groundedness_score).label("avg_groundedness"),
            func.avg(Message.relevance_score).label("avg_relevance"),
            func.count(Message.id).label("sample_size")
        )
        .join(Conversation)
        .filter(
            Conversation.tenant_id == current_user.tenant_id,
            Message.role == "bot",
            Message.created_at >= start_date,
            Message.groundedness_score != None
        )
    
    if bot_id:
        query = query.filter(Conversation.bot_id == bot_id)
        
    query = query.group_by("date").order_by("date")
    results = query.all()

    return [
        {
            "date": row.date,
            "groundedness": round(row.avg_groundedness, 2) if row.avg_groundedness else 0,
            "relevance": round(row.avg_relevance, 2) if row.avg_relevance else 0,
            "sample_size": row.sample_size
        } for row in results
    ]

@router.get("/bot-performance-matrix")
async def get_per_bot_performance(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns a matrix comparing all bots in the tenant by quality, speed, and volume.
    Used for the Performance Radar / Benchmark chart.
    """
    if current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Forbidden")

    # Group by Bot
    from models import Bot
    query = (
        db.query(
            Bot.id,
            Bot.name,
            func.avg(Message.groundedness_score).label("groundedness"),
            func.avg(Message.relevance_score).label("relevance"),
            func.avg(Message.ttft_ms).label("avg_latency"),
            func.count(Message.id).label("total_turns")
        )
        .join(Conversation, Bot.id == Conversation.bot_id)
        .join(Message, Conversation.id == Message.conversation_id)
        .filter(
            Bot.tenant_id == current_user.tenant_id,
            Message.role == "bot",
            Message.groundedness_score != None
        )
        .group_by(Bot.id, Bot.name)
    ).all()

    return [
        {
            "bot_id": row.id,
            "bot_name": row.name,
            "groundedness": round(row.groundedness, 2) if row.groundedness else 0,
            "relevance": round(row.relevance, 2) if row.relevance else 0,
            "latency": round(row.avg_latency, 0) if row.avg_latency else 0,
            "volume": row.total_turns
        } for row in query
    ]

@router.get("/hitl-stats")
async def get_hitl_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Aggregated stats for the Shadow Mode approval queue."""
    from models import ToolApproval
    
    stats = db.query(
        ToolApproval.status,
        func.count(ToolApproval.id)
    ).filter(
        ToolApproval.tenant_id == current_user.tenant_id
    ).group_by(ToolApproval.status).all()
    
    # Calculate Avg Authorization Latency (for resolved requests)
    # Using SQLite friendly julianday for verification
    avg_latency_query = db.query(
        func.avg(
            (func.julianday(ToolApproval.resolved_at) - func.julianday(ToolApproval.created_at)) * 86400.0
        )
    ).filter(
        ToolApproval.tenant_id == current_user.tenant_id,
        ToolApproval.resolved_at != None
    ).scalar()

    result = {row[0]: row[1] for row in stats}
    result["avg_latency_sec"] = round(avg_latency_query, 1) if avg_latency_query else 0
    return result
