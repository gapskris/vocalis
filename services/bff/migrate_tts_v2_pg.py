import psycopg2
import os
from urllib.parse import urlparse

def migrate():
    # Load from environment or use corrected default
    db_url = os.getenv("DATABASE_URL", "postgresql://vocalis:vocalis@127.0.0.1:5443/vocalis")
    
    print(f"Migrating database: {db_url}")
    
    try:
        conn = psycopg2.connect(db_url)
        cursor = conn.cursor()

        # Check if columns exist
        cursor.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'bots'
        """)
        columns = [row[0] for row in cursor.fetchall()]
        
        # Add tts_provider
        if "tts_provider" not in columns:
            print("Adding 'tts_provider' column to 'bots' table...")
            cursor.execute("ALTER TABLE bots ADD COLUMN tts_provider VARCHAR DEFAULT 'piper'")
        
        # Add tts_voice_id
        if "tts_voice_id" not in columns:
            print("Adding 'tts_voice_id' column to 'bots' table...")
            cursor.execute("ALTER TABLE bots ADD COLUMN tts_voice_id VARCHAR")
            
        # Add tts_cloning_reference
        if "tts_cloning_reference" not in columns:
            print("Adding 'tts_cloning_reference' column to 'bots' table...")
            cursor.execute("ALTER TABLE bots ADD COLUMN tts_cloning_reference VARCHAR")

        conn.commit()
        print("Migration successful.")
            
    except Exception as e:
        print(f"Migration failed: {e}")
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    migrate()
