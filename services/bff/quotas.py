from sqlalchemy.orm import Session
from datetime import datetime
from models import Tenant, UsageRecord
from typing import Tuple
from utils.logger import logger

from sqlalchemy import func

def check_tenant_quota(db: Session, tenant_id: int) -> Tuple[bool, str]:
    """
    Checks if a tenant has exceeded their daily financial quota.
    Returns (is_allowed, reason).
    """
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        return False, "Tenant not found"
    
    daily_limit = tenant.daily_limit
    today = datetime.utcnow().strftime("%Y-%m-%d")
    
    # Calculate current spend for today across ALL bots for this tenant
    total_amount = db.query(func.sum(UsageRecord.amount)).filter(
        UsageRecord.tenant_id == tenant_id,
        UsageRecord.date == today
    ).scalar() or 0.0
    
    if total_amount >= daily_limit:
        return False, f"Daily quota exceeded (${total_amount:.2f} / ${daily_limit:.2f})"
    
    return True, ""

def record_usage(db: Session, tenant_id: int, amount: float = 0.0, bot_id: int = None, **kwargs):
    """
    Priya Patel Goal #2: Records usage amount (spend) for a tenant & bot.
    Handles 'cost' alias and extra kwargs for robustness.
    """
    # Robustly extract amount if passed as 'cost' or other names
    final_amount = amount or kwargs.get("cost", 0.0)
    
    if final_amount <= 0:
        return
        
    today = datetime.utcnow().strftime("%Y-%m-%d")
    
    # Track granular record for this bot
    usage_record = db.query(UsageRecord).filter(
        UsageRecord.tenant_id == tenant_id,
        UsageRecord.bot_id == bot_id,
        UsageRecord.date == today
    ).first()
    
    if usage_record:
        usage_record.amount += final_amount
    else:
        usage_record = UsageRecord(
            tenant_id=tenant_id,
            bot_id=bot_id,
            date=today,
            amount=final_amount
        )
        db.add(usage_record)
    
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to save usage for bot {bot_id}: {e}")
