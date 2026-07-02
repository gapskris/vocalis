from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import ToolApproval, AuditLedger, User
from core.security import get_current_user
from typing import List, Optional
from datetime import datetime
from utils.audit import log_audit_event
from utils.logger import logger

router = APIRouter(prefix="/api/approvals", tags=["Enterprise HITL"])

@router.get("/pending", response_model=List[dict])
async def get_pending_approvals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all tool executions waiting for Human-In-The-Loop approval."""
    if current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Only Admins can access the HITL queue.")
        
    approvals = db.query(ToolApproval).filter(
        ToolApproval.tenant_id == current_user.tenant_id,
        ToolApproval.status == "pending"
    ).all()
    
    return [
        {
            "id": a.id,
            "bot_id": a.bot_id,
            "conversation_id": a.conversation_id,
            "tool_name": a.tool_name,
            "tool_input": a.tool_input,
            "created_at": a.created_at,
            "conflict_markers": a.conflict_markers or [],
            "fidelity_score": a.fidelity_score or 0.0
        } for a in approvals
    ]

@router.post("/{approval_id}/resolve")
async def resolve_approval(
    approval_id: int,
    action: str, # 'approve' or 'reject'
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Approve or Reject a pending tool execution. 
    Phase 4: Shadow Mode Resolution logic.
    """
    if current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Forbidden")

    approval = db.query(ToolApproval).filter(
        ToolApproval.id == approval_id,
        ToolApproval.tenant_id == current_user.tenant_id
    ).with_for_update().first()
    
    if not approval:
        raise HTTPException(status_code=404, detail="Approval request not found.")
        
    if approval.status != "pending":
        raise HTTPException(status_code=400, detail="This request has already been resolved.")

    approval.status = "approved" if action == "approve" else "rejected"
    approval.approver_id = current_user.id
    approval.resolved_at = datetime.utcnow()
    
    # Audit the resolution (Invariant 10: Traceability)
    log_audit_event(
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        action=f"HITL_{action.upper()}",
        resource_type="tool_execution",
        resource_id=str(approval.id),
        metadata={
            "tool_name": approval.tool_name,
            "conversation_id": approval.conversation_id
        }
    )
    
    db.commit()
    
    logger.info(f"[HITL] Admin {current_user.email} {action}ed tool {approval.tool_name} for Conv {approval.conversation_id}")
    
    return {
        "status": "success", 
        "message": f"Tool {approval.tool_name} has been {approval.status}.",
        "data": {
            "approval_id": approval.id,
            "conversation_id": approval.conversation_id,
            "bot_id": approval.bot_id,
            "status": approval.status
        }
    }
