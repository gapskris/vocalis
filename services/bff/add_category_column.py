
from core.config import settings
import psycopg2
from urllib.parse import urlparse

# Get DB URL from settings
DATABASE_URL = settings.DATABASE_URL

print(f"Connecting to DB...")

try:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    cur = conn.cursor()
    
    # Check if column exists
    cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name='bots' AND column_name='category';")
    if cur.fetchone():
        print("Column 'category' already exists in table 'bots'. Skipping.")
    else:
        print("Adding column 'category' to table 'bots'...")
        cur.execute("ALTER TABLE bots ADD COLUMN category VARCHAR DEFAULT 'general';")
        print("Column added successfully.")
        
    cur.close()
    conn.close()
    print("Migration script completed.")
    
except Exception as e:
    print(f"Error: {e}")
