from langchain_core.tools import tool
from loguru import logger
import httpx
from router_logic.config import settings
from typing import Dict, Any

@tool
async def execute_institutional_action(tool_id: str, args: Dict[str, Any], assistant: str, tenant_id: int) -> str:
    """
    Execute a standardized institutional enterprise action (e.g., Slack, Outlook, Salesforce).
    Only use this for authorized business integrations.
    
    Args:
        tool_id: The ID of the tool (e.g., 'slack_write', 'outlook_mail')
        args: Dictionary of arguments for the tool
        assistant: The ID of the assistant (format: tenant_X_botY)
        tenant_id: The ID of the tenant owning the assistant
    """
    logger.info(f"🚀 [BRAIN-PROXY] Invoking {tool_id} via RAG Service")
    
    url = f"{settings.RAG_SERVICE_URL}/api/tools/execute"
    headers = {"X-API-Key": settings.RAG_API_KEY}
    
    payload = {
        "tool_id": tool_id,
        "args": args,
        "bot_id": assistant,
        "tenant_id": str(tenant_id)
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            
            if response.status_code != 200:
                logger.error(f"❌ [BRAIN-PROXY] RAG Service returned {response.status_code}: {response.text}")
                return f"Execution Error: The institutional action layer returned status {response.status_code}"
                
            result = response.json()
            if result.get("status") == "success":
                logger.info(f"✅ [BRAIN-PROXY] {tool_id} successfully completed")
                return f"Action Success: {result.get('result')}"
            else:
                logger.error(f"❌ [BRAIN-PROXY] {tool_id} failed: {result.get('message')}")
                return f"Action Failure: {result.get('message')}"
                
    except Exception as e:
        logger.exception(f"❌ [BRAIN-PROXY] Connection error: {e}")
        return f"System Error: Could not connect to the institutional action gateway: {str(e)}"
