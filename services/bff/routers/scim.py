from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session
from database import get_db
from models import User, Tenant
from core.security import require_permission
from loguru import logger
import secrets

router = APIRouter(prefix="/api/scim/v2", tags=["SCIM"])

@router.get("/Users")
async def list_users(
    userName: str = None, 
    externalId: str = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("tenant:admin"))
):
    """Institutional-Elite: SCIM 2.0 User Search (Pillar 1)."""
    tenant_id = current_user.get("tenant_id")
    query = db.query(User).filter(User.tenant_id == tenant_id)
    
    if userName:
        query = query.filter(User.email == userName)
    if externalId:
        query = query.filter(User.external_id == externalId)
        
    users = query.all()
    
    return {
        "schemas": ["urn:ietf:params:scim:api:messages:2.0:ListResponse"],
        "totalResults": len(users),
        "Resources": [
            {
                "id": str(u.id),
                "userName": u.email,
                "name": {"formatted": u.name},
                "active": u.is_active,
                "externalId": u.external_id
            } for u in users
        ]
    }

@router.post("/Users")
async def create_user(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("tenant:admin"))
):
    """Institutional-Elite: SCIM 2.0 Automated Provisioning (Pillar 1)."""
    tenant_id = current_user.get("tenant_id")
    body = await request.json()
    
    email = body.get("userName")
    name = body.get("name", {}).get("formatted", email)
    external_id = body.get("externalId")
    
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=409, detail="User already exists")
        
    user = User(
        tenant_id=tenant_id,
        email=email,
        name=name,
        password_hash=f"[SCIM_PROVISIONED_{secrets.token_hex(8)}]",
        auth_source="sso",
        external_id=external_id,
        is_active=True
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    logger.info(f"👤 [SCIM] User provisioned: {email} (External ID: {external_id})")
    
    return {
        "id": str(user.id),
        "userName": user.email,
        "externalId": user.external_id
    }

@router.delete("/Users/{user_id}")
async def deprovision_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("tenant:admin"))
):
    """Institutional-Elite: SCIM 2.0 Automated Deprovisioning (Pillar 1)."""
    tenant_id = current_user.get("tenant_id")
    user = db.query(User).filter(User.id == user_id, User.tenant_id == tenant_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    user.is_active = False # Safe deprovisioning (soft delete)
    db.commit()
    
    logger.warning(f"👤 [SCIM] User deprovisioned: {user.email}")
    return Response(status_code=204)
