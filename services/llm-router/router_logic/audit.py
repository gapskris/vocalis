import hashlib
import json
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from sqlalchemy import Column, Integer, String, JSON, DateTime, ForeignKey
from database import Base
import datetime

class AuditLedger(Base):
    __tablename__ = "audit_ledger"
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String, index=True)
    actor_id = Column(Integer, nullable=True)
    action = Column(String, index=True)
    resource_type = Column(String, nullable=True)
    resource_id = Column(String, nullable=True)
    metadata_json = Column(JSON, nullable=True)
    previous_hash = Column(String, nullable=True)
    current_hash = Column(String, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)

class AuditManager:
    """
    Financial Phase: Manages the immutable, hash-chained audit ledger with CoT support.
    Ensures SEC auditability by tracking AI reasoning.
    """

    @staticmethod
    def _calculate_hash(data: str, previous_hash: Optional[str]) -> str:
        chain_string = f"{data}|{previous_hash or 'ORIGIN'}"
        return hashlib.sha256(chain_string.encode('utf-8')).hexdigest()

    @staticmethod
    def log_event(
        db: Session,
        tenant_id: str,
        action: str,
        actor_id: Optional[int] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AuditLedger:
        """Records a new event in the ledger, chaining it to the last entry."""
        last_entry = (
            db.query(AuditLedger)
            .filter(AuditLedger.tenant_id == str(tenant_id))
            .order_by(AuditLedger.id.desc())
            .first()
        )
        
        previous_hash = last_entry.current_hash if last_entry else None
        metadata_str = json.dumps(metadata or {}, sort_keys=True)
        event_payload = f"{action}:{resource_type or 'none'}:{resource_id or 'none'}:{metadata_str}"
        current_hash = AuditManager._calculate_hash(event_payload, previous_hash)
        
        new_audit = AuditLedger(
            tenant_id=str(tenant_id),
            actor_id=actor_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata_json=metadata,
            previous_hash=previous_hash,
            current_hash=current_hash
        )
        
        db.add(new_audit)
        db.commit()
        db.refresh(new_audit)
        return new_audit
