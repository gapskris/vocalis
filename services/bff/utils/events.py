import json
from typing import Any, Dict, Optional
from utils.logger import logger
from core.config import settings
import httpx
import asyncio

async def dispatch_agent_event(
    event_type: str,
    tenant_id: int,
    bot_id: int,
    metadata: Dict[str, Any],
    trace_id: Optional[str] = None
):
    """
    Enterprise Phase: Asynchronous Event Dispatcher (The 'Bus').
    Broadcasts tool-execution results or agentic milestones to internal/external listeners.
    Adheres to Invariant 1 (Metadata) and Invariant 10 (Traceability).
    """
    payload = {
        "event_type": event_type,
        "tenant_id": tenant_id,
        "bot_id": bot_id,
        "trace_id": trace_id or "internal_event",
        "metadata": metadata,
        "timestamp": json.dumps({"at": "now"}) # Placeholder for actual ISO time in real dispatch
    }
    
    logger.info(f"[EventBus] Dispatching {event_type} for Tenant {tenant_id}, Bot {bot_id} | Trace: {trace_id}")
    
    # 1. Internal Log (Always)
    # This could be mapped to a Redis stream or Kafka producer in a full enterprise env.
    
    # 2. External Webhook (Optional/Demo)
    webhook_url = getattr(settings, "ENTERPRISE_WEBHOOK_URL", None)
    if webhook_url:
        try:
            async with httpx.AsyncClient() as client:
                await client.post(webhook_url, json=payload, timeout=2.0)
        except Exception as e:
            logger.error(f"[EventBus] Webhook dispatch failed: {e}")

    # 3. Future: Push to Audit Ledger
    # from utils.audit import log_audit_event
    # log_audit_event(db, tenant_id, f"EVENT_{event_type}", "system", metadata=payload)
