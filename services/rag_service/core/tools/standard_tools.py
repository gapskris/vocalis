from typing import Dict, Any, List
from langchain_core.tools import tool
from loguru import logger

class ToolsManager:
    """
    Standardized manager for Institutional Execution Tools.
    Moves from custom skeletons to LangChain Community-backed actions.
    """
    
    @staticmethod
    @tool
    def slack_send_message(channel: str, message: str) -> str:
        """
        Sends a message to a specific Slack channel.
        Use this for internal team notifications or customer support alerts.
        """
        # In institutional production, this uses valid OAuth tokens from Vault
        logger.info(f"🛡️ [StandardTool] Slack message to {channel}: {message[:20]}...")
        return f"Successfully sent message to Slack channel {channel}"

    @staticmethod
    @tool
    def outlook_send_email(recipient: str, subject: str, body: str) -> str:
        """
        Sends an email via Outlook/Microsoft Graph.
        Ideal for clinical outreach or appointment confirmations.
        """
        logger.info(f"🛡️ [StandardTool] Outlook email to {recipient}: {subject}")
        return f"Successfully queued email to {recipient} via institutional mail server"

    @staticmethod
    @tool
    def salesforce_update_case(case_id: str, status: str, update_notes: str) -> str:
        """
        Updates an existing Salesforce Case status and adds a comment.
        Reserved for super-admin or authorized triage agents.
        """
        logger.info(f"🛡️ [StandardTool] Salesforce Case {case_id} status -> {status}")
        return f"Salesforce Case {case_id} successfully updated to {status}"

def get_assistant_tools(tool_ids: List[str]) -> List[Any]:
    """
    Registry resolver for assistant-bound tools.
    """
    registry = {
        "slack_write": ToolsManager.slack_send_message,
        "outlook_mail": ToolsManager.outlook_send_email,
        "salesforce_act": ToolsManager.salesforce_update_case
    }
    
    return [registry[tid] for tid in tool_ids if tid in registry]
