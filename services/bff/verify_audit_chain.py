import sys
import os
import json
from datetime import datetime

# Add the current directory to sys.path to find local imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal, engine, init_db
from core.audit import AuditManager
from utils.audit import log_audit_event
from models import AuditLedger, Tenant, User

def run_verification():
    print("=== Phase 100/101: Immutable Audit Ledger & Tombstone Verification ===")
    
    # 1. Ensure DB and seed data
    db = SessionLocal()
    try:
        # Get or create a test tenant
        tenant = db.query(Tenant).first()
        if not tenant:
            tenant = Tenant(name="Verification Tenant")
            db.add(tenant)
            db.commit()
            db.refresh(tenant)
        
        tenant_id = tenant.id
        print(f"[*] Using Tenant ID: {tenant_id}")
        
        # 0. Clean slate for verification
        print("[*] Clearing existing audit logs for clean chain verification...")
        db.query(AuditLedger).filter(AuditLedger.tenant_id == tenant_id).delete()
        db.commit()

        # 2. Generate a chain of events (Phase 100)
        print("\n[*] --- Phase 100: Basic Integrity Test ---")
        log_audit_event(db, tenant_id=tenant_id, action="VERIFY_START", resource_type="system", metadata={"step": 1})
        log_audit_event(db, tenant_id=tenant_id, action="VERIFY_CONFIG", resource_type="tenant", metadata={"step": 2})
        
        # Verify the chain
        is_valid = AuditManager.verify_chain(db, tenant_id)
        print(f"[RESULT] Chain Integrity: {'✅ VALID' if is_valid else '❌ INVALID'}")
        
        # 3. Simulate Tampering
        print("\n[*] --- Simulating Tamper Attempt ---")
        last_entry = db.query(AuditLedger).filter(AuditLedger.tenant_id == tenant_id).order_by(AuditLedger.id.desc()).first()
        if last_entry:
            original_meta = last_entry.metadata_json
            print(f"[*] Tampering with Record ID {last_entry.id}...")
            last_entry.metadata_json = {"step": 2, "tampered": True}
            db.commit()

            is_valid_after = AuditManager.verify_chain(db, tenant_id)
            print(f"[RESULT] Chain Integrity: {'✅ VALID' if is_valid_after else '❌ TAMPER DETECTED'}")
            
            # Revert tamper for next tests
            last_entry.metadata_json = original_meta
            db.commit()
            print("[*] Tamper reverted for subsequent tests.")

        # 4. Tombstone Pattern Verification (Phase 101)
        print("\n[*] --- Phase 101: Tombstone Pattern Verification ---")
        print("[*] Simulating full erasure flow (Tombstone)...")
        
        # Start Tombstone
        log_audit_event(db, tenant_id=tenant_id, action="TOMBSTONE_CREATED", resource_type="bot", resource_id="bot_999", metadata={"bot_name": "TestBot", "reason": "Verification"})
        
        # Simulate successful RAG response with destruction proof
        destruction_proof = {
            "shared_collection_cleaned": True,
            "private_collection_deleted": True,
            "optimized": True,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Finalize Tombstone
        log_audit_event(db, tenant_id=tenant_id, action="TOMBSTONE_FINALIZED", resource_type="bot", resource_id="bot_999", metadata={"destruction_proof": destruction_proof})
        
        print("[*] Checking chain integrity for Tombstone linkage...")
        is_valid_tombstone = AuditManager.verify_chain(db, tenant_id)
        print(f"[RESULT] Tombstone Chain Integrity: {'✅ VALID' if is_valid_tombstone else '❌ INVALID'}")
        
        if is_valid_tombstone:
            # Check for the specific sequence in the last 2 records
            records = db.query(AuditLedger).filter(AuditLedger.tenant_id == tenant_id).order_by(AuditLedger.id.desc()).limit(2).all()
            # records are [newest, second-newest]
            actions = [r.action for r in reversed(records)]
            print(f"[*] Audit Sequence: {' -> '.join(actions)}")
            if actions == ["TOMBSTONE_CREATED", "TOMBSTONE_FINALIZED"]:
                print("✅ SUCCESS: Tombstone lifecycle correctly recorded and cryptographically linked.")
            else:
                print(f"❌ FAILURE: Unexpected sequence {actions}")

    finally:
        db.close()

if __name__ == "__main__":
    run_verification()
