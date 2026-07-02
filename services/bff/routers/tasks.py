from fastapi import APIRouter, Depends, HTTPException
import httpx

from core.security import get_current_user
from core.config import settings
from utils.logger import logger

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])

RAG_SERVICE_URL = settings.RAG_SERVICE_URL
RAG_API_KEY = settings.RAG_API_KEY

@router.get("/{task_id}")
async def get_task_status(task_id: str, current_user: dict = Depends(get_current_user)):
    """
    Poll the status of a background ingestion task running on the RAG service Celery workers.
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{RAG_SERVICE_URL}/task/{task_id}",
                headers={"X-API-Key": RAG_API_KEY},
            )
            
            if resp.status_code == 200:
                # Return the status directly from the RAG service 
                # e.g., {"task_id": "...", "status": "PENDING" | "STARTED" | "SUCCESS" | "FAILURE"}
                return resp.json()
            else:
                logger.error(f"Failed to fetch task status for {task_id}: {resp.text}")
                raise HTTPException(status_code=resp.status_code, detail="Could not retrieve task status")
                
    except httpx.RequestError as e:
        logger.error(f"Error connecting to RAG service for task {task_id}: {e}")
        raise HTTPException(status_code=503, detail="RAG service unavailable")
