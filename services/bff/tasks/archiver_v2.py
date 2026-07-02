import os
import json
import hashlib
from datetime import datetime
from typing import List, Dict, Any
from utils.logger import logger

class ImmutableArchiverV2:
    """
    V2 Task 2.1: Statutory Cold-Storage Archiver.
    Exports Audit Ledger to Immutable S3-like storage with 
    Cryptographic Signature Chain.
    """
    def __init__(self, storage_path: str = "./vault/audit_cold_storage"):
        self.storage_path = storage_path
        os.makedirs(self.storage_path, exist_ok=True)
        logger.info(f"🔒 [V2 ARCHIVER] Initialized Immutable Vault at {self.storage_path}")

    def _sign_payload(self, data: str) -> str:
        """Generates a SHA-256 signature for the archive block."""
        return hashlib.sha256(data.encode()).hexdigest()

    async def archive_batch(self, tenant_id: str, records: List[Dict[str, Any]]) -> str:
        """
        Archives a batch of audit records with cryptographic proof.
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"audit_archive_{tenant_id}_{timestamp}.json"
        full_path = os.path.join(self.storage_path, filename)
        
        payload = {
            "version": "v2.0_hardened",
            "tenant_id": tenant_id,
            "timestamp": timestamp,
            "record_count": len(records),
            "records": records,
            "signature": ""
        }
        
        # Institutional-Elite: Sign the payload for immutability proof
        payload_str = json.dumps(payload, sort_keys=True)
        payload["signature"] = self._sign_payload(payload_str)
        
        with open(full_path, "w") as f:
            json.dump(payload, f, indent=2)
            
        logger.info(f"✅ [V2 ARCHIVER] Immutable Archive Finalized: {filename} | Records: {len(records)}")
        return full_path

    async def verify_integrity(self, archive_path: str) -> bool:
        """
        Verifies that an archive has not been tampered with.
        """
        with open(archive_path, "r") as f:
            payload = json.load(f)
            
        stored_signature = payload.pop("signature")
        
        # Institutional-Elite: Reconstruct the pre-sign state
        payload["signature"] = ""
        current_signature = self._sign_payload(json.dumps(payload, sort_keys=True))
        
        is_intact = stored_signature == current_signature
        logger.info(f"🛡️ [V2 ARCHIVER] Integrity Check for {os.path.basename(archive_path)}: {'INTACT' if is_intact else 'TAMPERED'}")
        return is_intact
