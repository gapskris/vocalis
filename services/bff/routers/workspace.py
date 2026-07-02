from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import List, Optional
import uuid

from core.security import get_current_user, get_password_hash
from database import get_db
from models import User
from utils.logger import logger

router = APIRouter(prefix="/api/workspace", tags=["Workspace"])

class UserResponse(BaseModel):
    id: int
    email: str
    name: str
    department: Optional[str]
    role: str
    
    class Config:
        orm_mode = True

class InviteRequest(BaseModel):
    email: EmailStr
    name: str
    role: str = "viewer"
    department: Optional[str] = None

class RoleUpdateRequest(BaseModel):
    role: str

@router.get("/members", response_model=List[UserResponse])
async def list_workspace_members(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all users within the current tenant."""
    tenant_id = current_user.get("tenant_id")
    users = db.query(User).filter(User.tenant_id == tenant_id).all()
    return users

@router.post("/invites")
async def invite_workspace_member(
    req: InviteRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new user in the tenant and generate a temporary password."""
    tenant_id = current_user.get("tenant_id")
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only workspace admins can invite members.")
        
    existing_user = db.query(User).filter(User.email == req.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="User with this email already exists.")
        
    # Generate random temp password
    import string, random
    temp_pass = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
    hashed_pass = get_password_hash(temp_pass)
    
    new_user = User(
        tenant_id=tenant_id,
        email=req.email,
        name=req.name,
        password_hash=hashed_pass,
        role=req.role,
        department=req.department
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    logger.info(f"Invited new workspace user {req.email} to tenant {tenant_id}")
    return {"message": "User invited", "temp_password": temp_pass}

@router.put("/members/{user_id}/role")
async def update_member_role(
    user_id: int,
    req: RoleUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a team member's global role."""
    tenant_id = current_user.get("tenant_id")
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only workspace admins can change roles.")
        
    if user_id == current_user.get("user_id"):
        raise HTTPException(status_code=400, detail="Cannot change your own role.")
        
    valid_roles = ["admin", "editor", "viewer"]
    if req.role not in valid_roles:
        raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of {valid_roles}")
        
    target_user = db.query(User).filter(User.id == user_id, User.tenant_id == tenant_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found in this workspace.")
        
    target_user.role = req.role
    db.commit()
    return {"message": "Role updated"}

@router.delete("/members/{user_id}")
async def remove_workspace_member(
    user_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove a user from the workspace."""
    tenant_id = current_user.get("tenant_id")
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only workspace admins can remove members.")
        
    if user_id == current_user.get("user_id"):
        raise HTTPException(status_code=400, detail="Cannot remove yourself.")
        
    target_user = db.query(User).filter(User.id == user_id, User.tenant_id == tenant_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found in this workspace.")
        
    db.delete(target_user)
    db.commit()
    return {"message": "User removed from workspace"}
