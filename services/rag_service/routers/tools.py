from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
from core.tools.standard_tools import get_assistant_tools
from core.security import get_api_key
from utils.logger import logger

router = APIRouter(prefix="/api/tools", tags=["Tool Execution"])

class ToolExecutionRequest(BaseModel):
    tool_id: str
    args: Dict[str, Any]
    bot_id: Optional[str] = None
    tenant_id: Optional[str] = None

@router.post("/execute")
async def execute_institutional_tool(
    payload: ToolExecutionRequest,
    _api_key: str = Depends(get_api_key)
):
    """
    Sovereign Execution Gateway.
    Invokes standardized action logic for authorized assistant blocks.
    """
    logger.info(f"🚀 [RAG-Tools] Executing {payload.tool_id} | Args: {payload.args}")
    
    # 1. Resolve Tool
    tools = get_assistant_tools([payload.tool_id])
    if not tools:
        logger.error(f"❌ [RAG-Tools] Tool {payload.tool_id} not found in institutional registry")
        raise HTTPException(status_code=404, detail=f"Tool {payload.tool_id} not found")
    
    tool_fn = tools[0]
    
    # 2. Invoke Logic
    try:
        # standard_tools.py tools are decorated with @tool, we use .run() or .invoke() 
        # or if they are static methods as I defined them:
        if hasattr(tool_fn, "invoke"):
            result = await tool_fn.ainvoke(payload.args)
        else:
            result = tool_fn(**payload.args)
            
        logger.info(f"✅ [RAG-Tools] {payload.tool_id} executed successfully")
        return {"status": "success", "result": result}
    
    except Exception as e:
        logger.exception(f"❌ [RAG-Tools] Execution failed for {payload.tool_id}")
        return {"status": "error", "message": str(e)}

@router.get("/list")
async def list_available_standard_tools(_api_key: str = Depends(get_api_key)):
    """List all tools currently registered in the RAG execution layer."""
    return {
        "tools": [
            {"id": "slack_write", "name": "Slack Message", "description": "Write to Slack channels"},
            {"id": "outlook_mail", "name": "Outlook Email", "description": "Send institutional emails"},
            {"id": "salesforce_act", "name": "Salesforce Update", "description": "Update CRM records"}
        ]
    }
