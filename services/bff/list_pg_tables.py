from sqlalchemy import text
from database import engine

def list_tables():
    print("Forensic Discovery: Listing all tables in 'public' schema...")
    try:
        with engine.connect() as conn:
            query = text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
            result = conn.execute(query).fetchall()
            print("Found Tables:")
            for row in result:
                print(f"  - {row[0]}")
                
            # Check 'bot' or 'bots' specifically
            for tname in ['bot', 'bots']:
                try:
                    conn.execute(text(f"SELECT 1 FROM {tname} LIMIT 1"))
                    print(f"VERIFIED: Table '{tname}' exists and is accessible.")
                except Exception:
                    print(f"NOT FOUND: Table '{tname}' does not exist.")
    except Exception as e:
        print(f"Discovery Error: {e}")

if __name__ == "__main__":
    list_tables()
