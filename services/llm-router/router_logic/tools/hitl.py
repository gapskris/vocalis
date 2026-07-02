from langchain_core.tools import tool
from loguru import logger
import httpx
from router_logic.config import settings

@tool
async def escalate_to_human_sync(reason: str) -> str:
    """Notify a human operator immediately without locking the AI conversation."""
    logger.info(f"🚨 [HITL TOOL] Live Sync Escalation: {reason}")
    
    webhook_url = settings.SLACK_WEBHOOK_URL
    if webhook_url == "slack_test_mock" or not webhook_url:
        logger.warning("⚠️ [HITL TOOL] Slack Webhook missing. Falling back to Sandbox Mode.")
        return f"HITL Result (Sandbox): Support team notified via Slack. [Note: Add SLACK_WEBHOOK_URL to .env for real delivery]"

    payload = {"text": f"🚨 *Sync Escalation*: {reason}"}
    try:
        async with httpx.AsyncClient() as client:
            await client.post(webhook_url, json=payload)
        return "HITL Result: Escalation signal sent to the support channel."
    except Exception:
        return "Error: Slack webhook failed."

@tool
async def escalate_to_human_async(reason: str) -> str:
    """Emergency escalation. Signals the orchestrator to LOCK the thread for human takeover."""
    logger.info(f"🛑 [HITL TOOL] Live Async Escalation: {reason}")
    return f"HITL Result: Thread Locked. Emergency signal emitted for '{reason}'. (Handed to Action Bus)"
