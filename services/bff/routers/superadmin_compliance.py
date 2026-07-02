from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from core.security import get_current_user
from utils.compliance import purge_expired_tenant_data, scrub_user_pii, purge_all_tenant_data
from utils.logger import logger
from models import Tenant, User, Conversation

router = APIRouter(prefix="/api/superadmin/compliance", tags=["Compliance"])

def require_superadmin(current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "super_admin":
        raise HTTPException(status_code=403, detail="Super admin access required")
    return current_user

@router.get("/status")
async def get_compliance_status(
    db: Session = Depends(get_db),
    _admin: dict = Depends(require_superadmin)
):
    """
    Module 9: Compliance Visibility.
    Returns summary of data age and retention policies across tenants.
    """
    tenants = db.query(Tenant).all()
    status_report = []
    
    for t in tenants:
        convo_count = db.query(Conversation).filter(Conversation.tenant_id == t.id).count()
        status_report.append({
            "tenant_id": t.id,
            "tenant_name": t.name,
            "retention_policy": f"{t.data_retention_days} days" if t.data_retention_days else "No Policy",
            "active_conversations": convo_count
        })
        
    return status_report

@router.post("/purge-now/{tenant_id}")
async def trigger_manual_purge(
    tenant_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _admin: dict = Depends(require_superadmin)
):
    """
    Module 9: Manual Compliance Purge.
    Triggers immediate cleanup for a specific tenant.
    """
    logger.warning(f"🛡️ [Compliance] Manual purge triggered for Tenant {tenant_id}")
    background_tasks.add_task(purge_expired_tenant_data, db, tenant_id)
    return {"message": "Purge task started in background."}

@router.delete("/user/{user_id}")
async def forget_user(
    user_id: int,
    db: Session = Depends(get_db),
    _admin: dict = Depends(require_superadmin)
):
    """
    Module 9: 'Right to be Forgotten' Endpoint.
    Surgically scrubs all PII and conversation history for an individual user.
    """
    success = await scrub_user_pii(db, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="User not found or scrub failed.")
    
    return {"message": f"User {user_id} has been forgotten (PII scrubbed)."}

@router.delete("/tenant/{tenant_id}")
async def delete_tenant_fully(
    tenant_id: int,
    db: Session = Depends(get_db),
    _admin: dict = Depends(require_superadmin)
):
    """
    Full Tenant Offboarding.
    Deletes all data associated with a tenant across SQL and VictoriaDB/Vector.
    """
    success = await purge_all_tenant_data(db, tenant_id)
    if not success:
        raise HTTPException(status_code=500, detail="Full tenant purge failed.")
    
    return {"message": f"Tenant {tenant_id} and all associated data have been purged."}
