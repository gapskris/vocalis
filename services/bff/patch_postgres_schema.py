import sqlalchemy
from sqlalchemy import create_engine, text
import os
import sys

# Align paths for BFF imports
sys.path.append(os.path.abspath(r'c:\DataScience\Vocalis_Voice_Agentic\services\bff'))

try:
    from core.config import settings
    DATABASE_URL = settings.DATABASE_URL
    
    print(f"--- POSTGRES SCHEMA STABILIZATION ---")
    print(f"Connecting to: {DATABASE_URL}")
    
    engine = create_engine(DATABASE_URL)
    
    with engine.connect() as conn:
        print("Injecting 'model_version' column...")
        try:
            conn.execute(text("ALTER TABLE messages ADD COLUMN model_version VARCHAR(100);"))
            print("Successfully added 'model_version'.")
        except Exception as e:
            if "already exists" in str(e).lower():
                print("'model_version' already exists, skipping.")
            else:
                raise e
                
        print("Injecting 'model_provider' column...")
        try:
            conn.execute(text("ALTER TABLE messages ADD COLUMN model_provider VARCHAR(50);"))
            print("Successfully added 'model_provider'.")
        except Exception as e:
            if "already exists" in str(e).lower():
                print("'model_provider' already exists, skipping.")
            else:
                raise e
        
        conn.commit()
        print("\n[SUCCESS] PostgreSQL schema is now synchronized with Vocalis v4.4.2.")

except Exception as e:
    print(f"\n[CRITICAL] Stabilization failed: {e}")
