import os
from sqlalchemy import text
from database import engine

def forensic_pg_check():
    print("Forensic Audit on: PostgreSQL Database")
    try:
        with engine.connect() as conn:
            # Check column existence
            query = text("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = 'bots' AND column_name = 'voice_barge_in_enabled';
            """)
            result = conn.execute(query).fetchone()
            
            if result:
                print(f"SUCCESS: 'voice_barge_in_enabled' column exists. Type: {result[1]}")
                
                # Check data distribution
                query_data = text("SELECT id, name, voice_barge_in_enabled FROM bots LIMIT 10")
                rows = conn.execute(query_data).fetchall()
                print("Sample records (ID, Name, Barge-in Enabled):")
                for r in rows:
                    print(f"  - {r}")
            else:
                print("FAILURE: 'voice_barge_in_enabled' column MISSING in PostgreSQL.")
                
    except Exception as e:
        print(f"Audit Error: {e}")

if __name__ == "__main__":
    forensic_pg_check()
