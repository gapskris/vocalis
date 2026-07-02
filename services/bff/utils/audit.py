from core.config import settings
from sqlalchemy.orm import Session
from models import SystemAudit, AuditLedger
from utils.logger import logger
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import os
import json
from core.audit import AuditManager

def log_audit_event(
    db: Session,
    tenant_id: int,
    action: str,
    resource_type: str,
    user_id: Optional[int] = None,
    resource_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None
):
    """
    Utility to record an administrative or security event in the IMMUTABLE AuditLedger.
    Phase 100: Uses AuditManager to ensure hash-chaining for legal defensibility.
    """
    try:
        verbosity = settings.AUDIT_LOG_VERBOSITY
        
        # NFR-PLAT-001: Verbosity Control (Metadata Stripping)
        if verbosity == "LOW" and metadata:
            # Strip large objects or strings to prevent DB bloat
            processed_metadata = {}
            for k, v in metadata.items():
                if len(str(v)) > 500:
                    processed_metadata[k] = "[TRUNCATED_FOR_STORAGE]"
                else:
                    processed_metadata[k] = v
            metadata = processed_metadata

        # Call the new AuditManager to create the hash-chained record
        AuditManager.log_event(
            db=db,
            tenant_id=tenant_id,
            action=action,
            actor_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata=metadata
        )
        
        # We also keep the legacy SystemAudit for backward compatibility in internal views 
        # (Optional: If we want to fully migrate, we can remove this later)
        audit_entry = SystemAudit(
            tenant_id=tenant_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            audit_metadata=metadata,
            ip_address=ip_address
        )
        db.add(audit_entry)
        db.commit()
    except Exception as e:
        logger.error(f"Failed to log audit event: {e}")
        db.rollback()

def cleanup_audit_logs(db: Session, days: int = 30):
    """
    Phase 4: Retention Policy (TTL)
    Deletes audit logs older than the specified number of days.
    """
    try:
        threshold = datetime.utcnow() - timedelta(days=days)
        deleted_count = db.query(SystemAudit).filter(SystemAudit.created_at < threshold).delete()
        db.commit()
        if deleted_count > 0:
            logger.info(f"Pruned {deleted_count} old audit logs (TTL: {days} days).")
        return deleted_count
    except Exception as e:
        logger.error(f"Audit cleanup failed: {e}")
        db.rollback()
        return 0
