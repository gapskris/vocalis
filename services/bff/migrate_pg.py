import sys
import os
from sqlalchemy import text
from database import engine

def migrate():
    print(f"Connecting to database to add voice_barge_in_enabled column...")
    try:
        with engine.connect() as conn:
            # PostgreSQL syntax: ADD COLUMN IF NOT EXISTS is supported in PG 9.6+
            # Our environment uses PostgreSQL.
            print("Executing ALTER TABLE bot ADD COLUMN IF NOT EXISTS voice_barge_in_enabled BOOLEAN DEFAULT TRUE...")
            conn.execute(text("ALTER TABLE bot ADD COLUMN IF NOT EXISTS voice_barge_in_enabled BOOLEAN DEFAULT TRUE"))
            conn.commit()
            print("Migration successful.")
    except Exception as e:
        print(f"Migration failed: {e}")
        # fallback if IF NOT EXISTS fails (older PG versions)
        try:
            with engine.connect() as conn:
                conn.execute(text("ALTER TABLE bot ADD COLUMN voice_barge_in_enabled BOOLEAN DEFAULT TRUE"))
                conn.commit()
                print("Migration successful (fall-back).")
        except Exception as e2:
            print(f"Fall-back also failed: {e2}")

if __name__ == "__main__":
    # Add CWD to path so it can find database.py
    sys.path.append(os.getcwd())
    migrate()
