from fastapi import APIRouter, Depends, HTTPException
from loguru import logger
from pydantic import BaseModel

import sys
import os
import importlib.util

router = APIRouter(prefix="/api/tools", tags=["Tools Sandbox"])

class ToolSimulationRequest(BaseModel):
    tool_name: str
    kwargs: dict

def _load_router_tool(module_path: str, function_name: str):
    """Dynamic tool loader to bypass namespace collisions on 'core'"""
    router_path = os.path.join(os.path.dirname(__file__), '..', '..', 'llm-router')
    abs_path = os.path.join(router_path, 'core', 'tools', f"{module_path}.py")
    
    spec = importlib.util.spec_from_file_location(f"router_tools_{module_path}", abs_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[f"router_tools_{module_path}"] = module
    spec.loader.exec_module(module)
    return getattr(module, function_name)

@router.post("/simulate")
async def simulate_tool(request: ToolSimulationRequest):
    """
    Directly invokes the backend python tool for sandbox testing.
    This bypasses the LLM to verify the tool logic is sound.
    """
    try:
        if request.tool_name == "escalate_to_human_sync":
            tool_fn = _load_router_tool("hitl", "escalate_to_human_sync")
        elif request.tool_name == "escalate_to_human_async":
            tool_fn = _load_router_tool("hitl", "escalate_to_human_async")
        elif request.tool_name == "check_calendar_availability":
            tool_fn = _load_router_tool("calendar", "check_calendar_availability")
        elif request.tool_name == "create_calendar_invite":
            tool_fn = _load_router_tool("calendar", "create_calendar_invite")
        elif request.tool_name == "search_the_web":
            tool_fn = _load_router_tool("web", "search_the_web")
        elif request.tool_name == "provision_cloud_resource":
            tool_fn = _load_router_tool("devops", "provision_cloud_resource")
        elif request.tool_name == "generate_analytics_chart":
            tool_fn = _load_router_tool("data_viz", "generate_analytics_chart")
        else:
            raise HTTPException(status_code=404, detail="Tool not found in Sandbox registry.")

        # LangChain tools wrap the function, we call it directly via .invoke
        result = tool_fn.invoke(request.kwargs)
        return {"result": result, "status": "success"}
    except Exception as e:
        logger.error(f"Sandbox Tool Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
