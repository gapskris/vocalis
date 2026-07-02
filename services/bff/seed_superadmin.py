import bcrypt
import os
import sys
from sqlalchemy.orm import Session
from datetime import datetime

# Add current directory to path to import local modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from database import SessionLocal, engine
    from models import User, Tenant
except ImportError as e:
    print(f"Import Error: {e}")
    print("Ensure you are running this from the services/bff directory or have it in your PYTHONPATH.")
    sys.exit(1)

# Credentials from .env (or defaults)
EMAIL = "superadmin@vocalis.io"
PASSWORD = "SuperAdmin123"
TENANT_NAME = "System"

def get_password_hash(password: str) -> str:
    """Hash a password using bcrypt with cost factor 12."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt(rounds=12)).decode('utf-8')

def seed():
    print(f"Connecting to database to seed superadmin...")
    db = SessionLocal()
    try:
        # 1. Ensure System Tenant exists
        system_tenant = db.query(Tenant).filter(Tenant.name == TENANT_NAME).first()
        if not system_tenant:
            print(f"Creating '{TENANT_NAME}' tenant...")
            system_tenant = Tenant(
                name=TENANT_NAME, 
                is_stealth=True,
                created_at=datetime.utcnow()
            )
            db.add(system_tenant)
            db.flush() # Get the ID for the user
        else:
            print(f"Tenant '{TENANT_NAME}' already exists (ID: {system_tenant.id}).")
        
        # 2. Ensure Superadmin user exists
        admin_user = db.query(User).filter(User.email == EMAIL).first()
        if not admin_user:
            print(f"Creating superadmin user: {EMAIL}...")
            hashed_pw = get_password_hash(PASSWORD)
            admin_user = User(
                tenant_id=system_tenant.id,
                email=EMAIL,
                name="Super Admin",
                password_hash=hashed_pw,
                role="super_admin",
                is_active=True,
                created_at=datetime.utcnow()
            )
            db.add(admin_user)
        else:
            print(f"Superadmin user {EMAIL} already exists. Updating password and role...")
            admin_user.password_hash = get_password_hash(PASSWORD)
            admin_user.role = "super_admin"
            admin_user.is_active = True
        
        db.commit()
        print("-" * 30)
        print("SUCCESS: Seeding completed.")
        print(f"Email: {EMAIL}")
        print(f"Password: {PASSWORD}")
        print("-" * 30)
    except Exception as e:
        db.rollback()
        print(f"CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    seed()
