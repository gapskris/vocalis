import httpx
from typing import Any, Dict, Optional
from core.config import settings
from loguru import logger

# Shift: Use a persistent client to avoid socket exhaustion and overhead per request.
_AUDIT_CLIENT = httpx.AsyncClient(timeout=5.0)

async def log_audit_event_remote(
    tenant_id: int,
    action: str,
    actor_id: Optional[int] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
):
    """
    Sends an audit log event to the BFF's internal audit endpoint.
    This ensures that the RAG service's actions are recorded in the immutable ledger.
    """
    url = f"{settings.BFF_SERVICE_URL}/api/internal/audit/log"
    headers = {"X-API-Key": settings.RAG_API_KEY}
    
    payload = {
        "tenant_id": tenant_id,
        "action": action,
        "actor_id": actor_id,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "metadata": metadata
    }
    
    # Filter out None values
    payload = {k: v for k, v in payload.items() if v is not None}
    
    try:
        response = await _AUDIT_CLIENT.post(url, json=payload, headers=headers)
        if response.status_code != 200:
            logger.error(f"[AUDIT_CLIENT] Remote audit logging failed: {response.status_code} {response.text}")
        else:
            logger.debug(f"[AUDIT_CLIENT] Successfully logged event: {action}")
    except Exception as e:
        logger.error(f"[AUDIT_CLIENT] Remote audit logging error: {e}")
