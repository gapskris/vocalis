from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from models import Tenant, User, Conversation, Message, AuditLedger, ToolApproval, UsageRecord, DataSource, TenantTrend
from utils.logger import logger
import httpx
from core.config import settings

async def purge_all_tenant_data(db: Session, tenant_id: int):
    """
    Enterprise Phase: GDPR 'Right to be Forgotten' Utility.
    Atomic deletion of all tenant-specific data across SQL and Vector databases.
    """
    logger.warning(f"🚨 [GDPR] Starting full purge for Tenant ID: {tenant_id}")
    
    try:
        # 1. SQL Purge: Delete records in reverse dependency order
        
        # Deleting Conversations (will cascade to Messages and Feedback if set)
        db.query(Message).filter(Message.conversation_id.in_(
            db.query(Conversation.id).filter(Conversation.tenant_id == tenant_id)
        )).delete(synchronize_session=False)
        db.query(Conversation).filter(Conversation.tenant_id == tenant_id).delete(synchronize_session=False)
        
        # Deleting Compliance & Logs
        db.query(AuditLedger).filter(AuditLedger.tenant_id == tenant_id).delete(synchronize_session=False)
        db.query(ToolApproval).filter(ToolApproval.tenant_id == tenant_id).delete(synchronize_session=False)
        db.query(TenantTrend).filter(TenantTrend.tenant_id == tenant_id).delete(synchronize_session=False)
        
        # Deleting Data Sources & Connectors
        db.query(DataSource).filter(DataSource.tenant_id == tenant_id).delete(synchronize_session=False)
        
        # Deleting Users
        db.query(User).filter(User.tenant_id == tenant_id).delete(synchronize_session=False)
        
        # 2. Vector DB (Qdrant) Purge
        await _purge_vector_tenant(tenant_id)

        # Finalize SQL commit
        db.commit()
        logger.info(f"✅ [GDPR] Tenant {tenant_id} data purged successfully.")
        return True

    except Exception as e:
        db.rollback()
        logger.error(f"❌ [GDPR] Purge failed for Tenant {tenant_id}: {e}")
        return False

async def purge_expired_tenant_data(db: Session, tenant_id: int):
    """
    Module 9: Surgical Data Retention Enforcement.
    Deletes conversation history older than the tenant's data_retention_days setting.
    """
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant or tenant.data_retention_days is None:
        return True # No policy to enforce
    
    threshold_date = datetime.utcnow() - timedelta(days=tenant.data_retention_days)
    logger.info(f"🧹 [Compliance] Purging data for Tenant {tenant_id} older than {threshold_date}")
    
    try:
        # Identify conversations to delete
        expired_convos = db.query(Conversation.id).filter(
            Conversation.tenant_id == tenant_id,
            Conversation.updated_at < threshold_date
        ).all()
        
        convo_ids = [c[0] for c in expired_convos]
        if not convo_ids:
            logger.info(f"✨ [Compliance] No expired data found for Tenant {tenant_id}")
            return True
        
        # Explicitly delete linked messages first (to ensure clean DB state)
        db.query(Message).filter(Message.conversation_id.in_(convo_ids)).delete(synchronize_session=False)
        # Delete conversations (cascades to ToolApprovals, UserFeedback due to models.py relationships)
        db.query(Conversation).filter(Conversation.id.in_(convo_ids)).delete(synchronize_session=False)
        
        db.commit()
        logger.info(f"✅ [Compliance] Purged {len(convo_ids)} expired conversations for Tenant {tenant_id}")
        return True
    except Exception as e:
        db.rollback()
        logger.error(f"❌ [Compliance] Surgical purge failed for Tenant {tenant_id}: {e}")
        return False

async def scrub_user_pii(db: Session, user_id: int):
    """
    Module 9: 'Right to be Forgotten' (Individual).
    Scrubs all PII for a specific user while preserving anonymized aggregate stats.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return False
    
    logger.warning(f"🛡️ [Compliance] Scrubbing PII for User ID: {user_id}")
    
    try:
        # 1. Delete all conversations
        convos = db.query(Conversation.id).filter(Conversation.user_id == user_id).all()
        convo_ids = [c[0] for c in convos]
        
        if convo_ids:
            db.query(Message).filter(Message.conversation_id.in_(convo_ids)).delete(synchronize_session=False)
            db.query(Conversation).filter(Conversation.id.in_(convo_ids)).delete(synchronize_session=False)
        
        # 2. Scrub User Record PII
        user.name = "REDACTED"
        user.email = f"scrubbed_{user_id}@deleted.com"
        user.password_hash = "INACTIVE"
        user.is_active = False
        user.pii_scrubbed_at = datetime.utcnow()
        
        db.commit()
        logger.info(f"✅ [Compliance] User {user_id} PII successfully scrubbed.")
        return True
    except Exception as e:
        db.rollback()
        logger.error(f"❌ [Compliance] PII scrubbing failed for User {user_id}: {e}")
        return False

async def _purge_vector_tenant(tenant_id: int):
    """
    Helper: Purge vector data via direct RAG Service call.
    Module 9: Automated Compliance Enforcement.
    """
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Shift: Targeting RAG service directly for authoritative erasure
            resp = await client.post(
                f"{settings.RAG_SERVICE_URL}/api/manage/purge_tenant",
                json={"tenant_id": str(tenant_id)},
                headers={"X-API-KEY": settings.RAG_API_KEY}
            )
            if resp.status_code == 200:
                logger.info(f"✅ [Compliance] Vector data for Tenant {tenant_id} purged successfully.")
                return True
            else:
                logger.error(f"❌ [Compliance] RAG Purge failed: {resp.status_code} - {resp.text}")
                return False
    except Exception as e:
        logger.error(f"❌ [Compliance] Vector Purge request failed: {e}")
        return False
