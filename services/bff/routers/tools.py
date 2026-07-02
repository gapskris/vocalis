from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from pydantic import BaseModel

from database import get_db
from core.security import get_current_user
from utils.logger import logger
from models import Bot

router = APIRouter(prefix="/api/tools", tags=["Execution Tools"])

class ToolAssociation(BaseModel):
    bot_id: int
    tool_id: str
    config: Dict[str, Any]

# --- Static Tool Registry (Module 5 Standardization) ---
# In production, this would be backed by a DB or dynamic discovery service
INSTITUTIONAL_TOOLS = [
    {
        "id": "slack_write",
        "name": "Slack Action",
        "description": "Post messages and manage threads.",
        "category": "Communication",
        "provider": "langchain_community"
    },
    {
        "id": "outlook_mail",
        "name": "Outlook Mailbox",
        "description": "Send emails and manage drafts.",
        "category": "Communication",
        "provider": "langchain_community"
    },
    {
        "id": "salesforce_act",
        "name": "Salesforce Update",
        "description": "Modify CRM records and cases.",
        "category": "Enterprise",
        "provider": "rest_api"
    }
]

@router.get("/registry")
async def get_tool_registry(current_user: dict = Depends(get_current_user)):
    """List all available standardized tools from the institutional registry."""
    return INSTITUTIONAL_TOOLS

@router.post("/associate")
async def associate_tool_to_bot(
    payload: ToolAssociation,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Associate a standardized tool with a specific assistant.
    Move from skeletons to validated tool configurations.
    """
    bot = db.query(Bot).filter(Bot.id == payload.bot_id, Bot.tenant_id == current_user["tenant_id"]).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Assistant not found")
    
    logger.info(f"🛡️ [Tools] Associating tool {payload.tool_id} with Assistant {bot.id}")
    
    # In this phase, we update the metadata to include the tool configuration
    # This matches the 'RAG Ingestion' pattern but for 'Execution'
    if not bot.metadata:
        bot.metadata = {}
    
    if "execution_tools" not in bot.metadata:
        bot.metadata["execution_tools"] = []
    
    # Check if tool already associated
    existing = [t for t in bot.metadata["execution_tools"] if t["id"] == payload.tool_id]
    if existing:
        existing[0]["config"] = payload.config
    else:
        bot.metadata["execution_tools"].append({
            "id": payload.tool_id,
            "config": payload.config,
            "status": "active"
        })
    
    db.commit()
    return {"status": "success", "message": f"Tool {payload.tool_id} linked to {bot.name}"}

@router.get("/bot/{bot_id}")
async def get_bot_tools(
    bot_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """List all execution tools associated with a specific assistant."""
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == current_user["tenant_id"]).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Assistant not found")
    
    return bot.metadata.get("execution_tools", [])
