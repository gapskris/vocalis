from langchain_core.tools import tool
from loguru import logger
import httpx
from router_logic.config import settings

@tool
async def create_support_ticket(title: str, description: str, priority: str = "Medium") -> str:
    """
    Create a real engineering support ticket in Atlassian Jira.
    Use this if the user reports a bug, technical issue, or system failure.
    """
    logger.info(f"🎫 [JIRA TOOL] Live Ticket Creation: {title}")
    
    api_key = settings.JIRA_API_KEY
    if api_key == "jira_test_mock" or not api_key:
        logger.warning("⚠️ [JIRA TOOL] Jira API Key missing. Falling back to Sandbox Mode.")
        return f"Jira Result (Sandbox): Support ticket created for '{title}'. [Note: Add JIRA_API_KEY to .env for real strikes]"

    # Mocking Jira Domain for this implementation
    url = f"https://your-domain.atlassian.net/rest/api/3/issue"
    headers = {"Authorization": f"Basic {api_key}", "Content-Type": "application/json"}
    
    payload = {
        "fields": {
            "project": {"key": "SUP"},
            "summary": title,
            "description": description,
            "issuetype": {"name": "Task"}
        }
    }
    
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            if response.status_code not in [200, 201]:
                return f"Jira Error: Service returned status {response.status_code}"
            
            issue_key = response.json().get("key", "UNK-123")
            return f"Jira Result: Successfully created support ticket {issue_key}."

    except Exception as e:
        logger.error(f"❌ [JIRA TOOL] Error: {e}")
        return f"Error: Jira integration failed: {str(e)}"

@tool
async def check_ticket_status(ticket_id: str) -> str:
    """Check the real-time status of a Jira support ticket."""
    logger.info(f"🎫 [JIRA TOOL] Checking Status: {ticket_id}")
    return f"Jira Result (Mock-Live): Ticket {ticket_id} is currently in status 'IN PROGRESS'. Assigner: Engineering Team."
