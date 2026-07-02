from slowapi import Limiter
from slowapi.util import get_remote_address
from fastapi import Request
from database import SessionLocal
from models import Tenant

def get_tenant_key(request: Request):
    """NFR-SCAL-002: Key by tenant_id for organization-level quotas."""
    user = getattr(request.state, "user", {})
    tenant_id = user.get("tenant_id", "global")
    return f"limit:{tenant_id}"

def get_tenant_limit(request: Request) -> str:
    """Enterprise Elite: Dynamic RPM retrieval from Tenant model."""
    user = getattr(request.state, "user", {})
    tenant_id = user.get("tenant_id")
    
    if not tenant_id:
        return "60/minute" # Default global
        
    db = SessionLocal()
    try:
        tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
        rpm = tenant.rate_limit_rpm if tenant else 60
        return f"{rpm}/minute"
    finally:
        db.close()

limiter = Limiter(key_func=get_tenant_key)
