from sqlalchemy import text
from database import engine

def test_access():
    print("Testing PostgreSQL Access...")
    try:
        with engine.connect() as conn:
            # 1. Try 'bots'
            try:
                conn.execute(text("SELECT 1 FROM bots LIMIT 1"))
                print("SUCCESS: Accessible as 'bots'")
            except Exception as e:
                print(f"FAIL 'bots': {e}")
            
            # 2. Try 'bot'
            try:
                conn.execute(text("SELECT 1 FROM bot LIMIT 1"))
                print("SUCCESS: Accessible as 'bot'")
            except Exception as e:
                print(f"FAIL 'bot': {e}")
                
            # 3. List tables again carefully
            query = text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
            result = conn.execute(query).fetchall()
            print("Information Schema Tables:", [r[0] for r in result])

    except Exception as e:
        print(f"Connection Error: {e}")

if __name__ == "__main__":
    test_access()
