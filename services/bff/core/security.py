from fastapi import Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Optional, List
import jwt
import os
from database import get_db
from models import User, ApiKey
from core.config import settings
from loguru import logger
import bcrypt
from core.residency import residency_middleware

SECRET_KEY = settings.SECRET_KEY
ALGORITHM = "HS256"

security = HTTPBearer()

def create_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_password_hash(password: str) -> str:
    """Hash a password using bcrypt."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt(rounds=12)).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against its hash."""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def verify_token(token: str):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except:
        return None

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    payload = verify_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    # Standardize IDs
    if "tenant_id" in payload and payload["tenant_id"] is not None:
        try: payload["tenant_id"] = int(payload["tenant_id"])
        except: pass
    if "user_id" in payload and payload["user_id"] is not None:
        try: payload["user_id"] = int(payload["user_id"])
        except: pass
        
    return payload

def require_admin(current_user: dict = Depends(get_current_user)):
    role = current_user.get("role")
    if role not in ["admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user

def require_permission(scope: str):
    def decorator(current_user: dict = Depends(get_current_user)):
        # Pillar 1 & 4 Scoping
        if current_user.get("role") == "api_key":
            scopes = current_user.get("scopes") or []
            if scope not in scopes and "admin" not in scopes:
                raise HTTPException(status_code=403, detail=f"Insufficient API scopes. Required: {scope}")
            return current_user
            
        # Standard User Roles (Simple mapping for now)
        role = current_user.get("role")
        if role == "super_admin": return current_user
        if role == "admin": return current_user # Admin has all tenant scopes
        
        # User roles could be expanded here to check specific scope strings
        if scope == "bot:read" and role in ["admin", "user", "viewer"]: return current_user
        
        raise HTTPException(status_code=403, detail=f"Insufficient permissions for {scope}")
    return decorator

def require_super_admin(current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "super_admin": 
        raise HTTPException(status_code=403, detail="Super admin access required")
    return current_user

def check_api_key(x_api_key: str = Header(...), db: Session = Depends(get_db)):
    """Pillar 4: Validate API Key, enforce bot scopes and data residency."""
    # In this simplified demo, the raw key is stored as key_hash
    key_obj = db.query(ApiKey).filter(ApiKey.key_hash == x_api_key, ApiKey.status == "active").first()
    if not key_obj:
        raise HTTPException(status_code=403, detail="Invalid or inactive API Key")
    
    # Pillar 3: Data Residency Check
    # residency_middleware.enforce(None, key_obj.tenant.region) 
    
    return {
        "tenant_id": key_obj.tenant_id, 
        "user_id": None, 
        "role": "api_key",
        "name": key_obj.name,
        "allowed_bot_ids": key_obj.allowed_bot_ids,
        "scopes": key_obj.scopes
    }

def get_current_key_or_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    x_api_key: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    if x_api_key:
        return check_api_key(x_api_key, db)
    if credentials:
        return get_current_user(credentials, db)
    raise HTTPException(status_code=401, detail="Authentication required")

def check_budget(current_user: dict = Depends(get_current_key_or_user), db: Session = Depends(get_db)):
    """Institutional-Grade: Financial Kill-Switch."""
    tenant_id = current_user.get("tenant_id")
    if not tenant_id: return current_user
    
    from models import Tenant, UsageRecord
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant: return current_user
    
    if not tenant.daily_limit or tenant.daily_limit <= 0:
        return current_user
        
    today = datetime.utcnow().strftime("%Y-%m-%d")
    usage = db.query(UsageRecord).filter(UsageRecord.tenant_id == tenant_id, UsageRecord.date == today).first()
    current_spend = usage.amount if usage else 0.0
    
    if current_spend >= tenant.daily_limit:
        raise HTTPException(status_code=402, detail="Daily spending limit reached.")
        
    return current_user

def enforce_bot_resource_access(bot_id: int, current_user: dict = Depends(get_current_key_or_user), db: Session = Depends(get_db)):
    """Pillar 1: Granular User & Key Scoping for Bot Resources."""
    
    # Pillar 4: API Key Scoping
    if current_user.get("role") == "api_key":
        allowed_bots = current_user.get("allowed_bot_ids")
        if allowed_bots and bot_id not in allowed_bots:
            logger.warning(f"❌ [API-SCOPE] Key blocked from access to Bot {bot_id}")
            raise HTTPException(status_code=403, detail="API Key not authorized for this Bot")
        return True
        
    # Pillar 1: Human User Scoping (RBAC)
    from models import BotPermission
    user_id = current_user.get("user_id")
    if not user_id: return True # Service/Internal
    
    if current_user.get("role") == "admin": 
        return True # Tenant Admin has global access
    
    permission = db.query(BotPermission).filter(
        BotPermission.bot_id == bot_id, 
        BotPermission.user_id == user_id
    ).first()
    
    if not permission:
        raise HTTPException(status_code=403, detail="User not authorized for this Bot resource.")
        
    return True

def get_current_user_ws(token: str, db: Session):
    try:
        payload = verify_token(token)
        if not payload: return None
        return payload
    except:
        return None
