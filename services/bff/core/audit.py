import hashlib
import json
from datetime import datetime
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from models import AuditLedger

class AuditManager:
    """
    Phase 100: Manages the immutable, hash-chained audit ledger.
    Ensures that every system event is cryptographically linked to the previous one.
    """

    @staticmethod
    def _calculate_hash(data: str, previous_hash: Optional[str]) -> str:
        """Calculates SHA-256 hash of (Data + PreviousHash)"""
        chain_string = f"{data}|{previous_hash or 'ORIGIN'}"
        return hashlib.sha256(chain_string.encode('utf-8')).hexdigest()

    @staticmethod
    def log_event(
        db: Session,
        tenant_id: int,
        action: str,
        actor_id: Optional[int] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AuditLedger:
        """
        Records a new event in the ledger, chaining it to the last entry for protection.
        """
        # 1. Fetch the last entry for this tenant to get its hash
        last_entry = (
            db.query(AuditLedger)
            .filter(AuditLedger.tenant_id == tenant_id)
            .order_by(AuditLedger.id.desc())
            .first()
        )
        
        previous_hash = last_entry.current_hash if last_entry else None
        
        # 2. Serialize metadata for hashing
        metadata_str = json.dumps(metadata or {}, sort_keys=True)
        event_payload = f"{action}:{resource_type or 'none'}:{resource_id or 'none'}:{metadata_str}"
        
        # 3. Calculate current hash
        current_hash = AuditManager._calculate_hash(event_payload, previous_hash)
        
        # 4. Save to database
        new_audit = AuditLedger(
            tenant_id=tenant_id,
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

    @staticmethod
    def verify_chain(db: Session, tenant_id: int) -> bool:
        """
        Verifies the cryptographic integrity of the entire audit chain for a tenant.
        Returns True if valid, False if tampered.
        """
        records = (
            db.query(AuditLedger)
            .filter(AuditLedger.tenant_id == tenant_id)
            .order_by(AuditLedger.id.asc())
            .all()
        )
        
        expected_prev_hash = None
        for record in records:
            # Check if previous pointer matches
            if record.previous_hash != expected_prev_hash:
                return False
                
            # Re-calculate current hash
            metadata_str = json.dumps(record.metadata_json or {}, sort_keys=True)
            event_payload = f"{record.action}:{record.resource_type or 'none'}:{record.resource_id or 'none'}:{metadata_str}"
            actual_curr_hash = AuditManager._calculate_hash(event_payload, record.previous_hash)
            
            if record.current_hash != actual_curr_hash:
                return False
                
            expected_prev_hash = record.current_hash
            
        return True
