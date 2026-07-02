import bcrypt
import re
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field, field_validator

from database import get_db
from models import User, Tenant, PasswordResetToken
from core.security import create_token, verify_token, get_current_user
from core.limiter import limiter
from utils.audit import log_audit_event
from utils.logger import logger
from core.auth_sso import OIDCAuthManager
import jwt
import secrets
import hashlib

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    user_id: int
    tenant_name: Optional[str] = None
    user_name: Optional[str] = None
    token_type: str = "bearer"

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class SignupRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    company_name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    @field_validator('password')
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        errors = []
        if len(v) < 8:
            errors.append('at least 8 characters')
        if not re.search(r'[A-Z]', v):
            errors.append('one uppercase letter')
        if not re.search(r'[a-z]', v):
            errors.append('one lowercase letter')
        if not re.search(r'[0-9]', v):
            errors.append('one number')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            errors.append('one special character')
        if errors:
            raise ValueError(f"Password must contain: {', '.join(errors)}")
        return v

class RefreshRequest(BaseModel):
    refresh_token: str

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str = Field(..., min_length=8, max_length=128)
    @field_validator('new_password')
    @classmethod
    def validate_new_password_strength(cls, v: str) -> str:
        if len(v) < 8 or not re.search(r'[A-Z]', v) or not re.search(r'[a-z]', v) or not re.search(r'[0-9]', v) or not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
             raise ValueError('Password too weak - must include uppercase, lowercase, number, and special character.')
        return v

class ForgotRequest(BaseModel):
    email: EmailStr

class ResetRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)
    @field_validator('new_password')
    @classmethod
    def validate_reset_password_strength(cls, v: str) -> str:
        if len(v) < 8 or not re.search(r'[A-Z]', v) or not re.search(r'[a-z]', v) or not re.search(r'[0-9]', v) or not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
             raise ValueError('Password too weak - must include uppercase, lowercase, number, and special character.')
        return v

@router.post("/login", response_model=TokenResponse)
@limiter.limit("20/minute")
async def login(req: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    
    if user:
        # Check if account is currently locked
        if user.lockout_until and user.lockout_until > datetime.utcnow():
            lockout_mins = int((user.lockout_until - datetime.utcnow()).total_seconds() / 60) + 1
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, 
                detail=f"Account temporarily locked. Please try again in {lockout_mins} minutes."
            )
            
    # FR-AUTH-011: return generic error to prevent user enumeration
    if not user or not bcrypt.checkpw(req.password.encode('utf-8'), user.password_hash.encode('utf-8')):
        if user:
            # Phase 24 Defensive Fix: handle NULL failed_login_attempts
            if user.failed_login_attempts is None:
                user.failed_login_attempts = 0
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= 5:
                user.lockout_until = datetime.utcnow() + timedelta(minutes=15)
                logger.warning(f"[AUTH] User {req.email} locked out until {user.lockout_until}")
            db.commit()
            
        logger.warning(f"[AUTH] Failed login attempt for {req.email} from {request.client.host if request.client else 'unknown'}")
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Successful login: reset failed attempts and lockout
    user.failed_login_attempts = 0
    user.lockout_until = None
    db.commit()
    
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated. Please contact support.")
    
    access = create_token({"sub": user.email, "tenant_id": user.tenant_id, "user_id": user.id, "role": user.role, "type": "access"}, timedelta(minutes=60))  # FR-AUTH-008
    refresh = create_token({"sub": user.email, "tenant_id": user.tenant_id, "user_id": user.id, "role": user.role, "type": "refresh"}, timedelta(days=7))  # FR-AUTH-009
    
    # Enrich audit event with device context
    ua = request.headers.get("user-agent", "Unknown")
    log_audit_event(
        db, 
        tenant_id=user.tenant_id, 
        user_id=user.id, 
        action="LOGIN", 
        resource_type="auth", 
        ip_address=request.client.host if request.client else None,
        metadata={"user_agent": ua}
    )
    return TokenResponse(
        access_token=access, 
        refresh_token=refresh, 
        user_id=user.id,
        tenant_name=user.tenant.name if user.tenant else "Default", 
        user_name=user.name
    )

@router.post("/signup", response_model=TokenResponse)
@limiter.limit("3/hour")
async def signup(req: SignupRequest, request: Request, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == req.email).first(): raise HTTPException(status_code=400, detail="An account with this email already exists. Please log in instead.")
    try:
        tenant = Tenant(name=req.company_name)
        db.add(tenant); db.flush()
        # FR-AUTH-004: hash passwords using bcrypt (cost factor: 12)
        password_hash = bcrypt.hashpw(req.password.encode('utf-8'), bcrypt.gensalt(rounds=12)).decode('utf-8')
        user = User(tenant_id=tenant.id, email=req.email, name=req.name, password_hash=password_hash, role="admin", is_active=1)
        db.add(user); db.commit(); db.refresh(user)
        access = create_token({"sub": user.email, "tenant_id": user.tenant_id, "user_id": user.id, "role": user.role, "type": "access"}, timedelta(minutes=60))  # FR-AUTH-008
        refresh = create_token({"sub": user.email, "tenant_id": user.tenant_id, "user_id": user.id, "role": user.role, "type": "refresh"}, timedelta(days=7))  # FR-AUTH-009
        return TokenResponse(
            access_token=access, 
            refresh_token=refresh, 
            user_id=user.id,
            tenant_name=tenant.name, 
            user_name=user.name
        )
    except Exception as e: db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == current_user["sub"]).first()
    if not user: raise HTTPException(status_code=404, detail="User not found")
    return {
        "email": user.email, 
        "name": user.name, 
        "role": user.role,
        "tenant_id": user.tenant_id, 
        "tenant_name": user.tenant.name if user.tenant else "Default", 
        "user_id": user.id
    }

@router.post("/change-password")
async def change_password(req: ChangePasswordRequest, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == current_user["sub"]).first()
    if not user: raise HTTPException(status_code=404, detail="User not found")
    
    if not bcrypt.checkpw(req.old_password.encode('utf-8'), user.password_hash.encode('utf-8')):
        raise HTTPException(status_code=400, detail="Invalid current password")
    
    # FR-AUTH-004: hash passwords using bcrypt (cost factor: 12)
    hashed = bcrypt.hashpw(req.new_password.encode('utf-8'), bcrypt.gensalt(rounds=12)).decode('utf-8')
    user.password_hash = hashed
    db.commit()
    log_audit_event(db, tenant_id=user.tenant_id, user_id=user.id, action="CHANGE_PASSWORD", resource_type="auth")
    return {"status": "ok", "message": "Password changed successfully"}


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(req: RefreshRequest, db: Session = Depends(get_db)):
    """Exchange a valid refresh token for a new access + refresh token pair."""
    payload = verify_token(req.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    user = db.query(User).filter(User.email == payload["sub"]).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    access = create_token({"sub": user.email, "tenant_id": user.tenant_id, "user_id": user.id, "role": user.role, "type": "access"}, timedelta(minutes=60))  # FR-AUTH-008
    refresh = create_token({"sub": user.email, "tenant_id": user.tenant_id, "user_id": user.id, "role": user.role, "type": "refresh"}, timedelta(days=7))  # FR-AUTH-009
    return TokenResponse(
        access_token=access, 
        refresh_token=refresh, 
        user_id=user.id,
        tenant_name=user.tenant.name if user.tenant else "Default", 
        user_name=user.name
    )

@router.post("/forgot-password")
async def forgot_password(req: ForgotRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user:
        # Generic response to prevent enumeration
        return {"message": "If an account exists with this email, a reset link has been sent."}
    
    # Generate token
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    expires_at = datetime.utcnow() + timedelta(hours=1)
    
    # Invalidate previous tokens
    db.query(PasswordResetToken).filter(PasswordResetToken.user_id == user.id).update({"is_used": True})
    
    db_token = PasswordResetToken(user_id=user.id, token_hash=token_hash, expires_at=expires_at)
    db.add(db_token)
    db.commit()
    
    # NFR-AUTH-RESET: In production, send email. In dev, log token.
    logger.info(f"PASSWORD RESET REQUEST: User {user.email}, Token: {token}")
    logger.debug(f"Reset Token for {user.email} is {token}")
    
    return {"message": "If an account exists with this email, a reset link has been sent."}

@router.post("/reset-password")
async def reset_password(req: ResetRequest, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(req.token.encode()).hexdigest()
    db_token = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == token_hash,
        PasswordResetToken.is_used == False,
        PasswordResetToken.expires_at > datetime.utcnow()
    ).first()
    
    if not db_token:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    
    user = db.query(User).filter(User.id == db_token.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    # Update password
    hashed_password = bcrypt.hashpw(req.new_password.encode('utf-8'), bcrypt.gensalt(rounds=12)).decode('utf-8')
    user.password_hash = hashed_password
    
    # Reset lockout and attempts
    user.failed_login_attempts = 0
    user.lockout_until = None
    db_token.is_used = True
    
    db.commit()
    return {"message": "Password updated successfully"}
