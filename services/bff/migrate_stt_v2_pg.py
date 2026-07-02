import os
import psycopg2
from dotenv import load_dotenv

# Load environment logic
env_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_path):
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()

# Standardized DB Context
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5443") 
DB_NAME = os.getenv("DB_NAME", "vocalis") # Corrected from 'vocalis_agentic'
DB_USER = os.getenv("DB_USER", "vocalis") # Corrected from 'postgres'
DB_PASS = os.getenv("DB_PASS", "vocalis") # Corrected from 'postgres'

def migrate():
    print(f"Connecting to PostgreSQL at {DB_HOST}:{DB_PORT}...")
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASS
        )
        conn.autocommit = True
        cur = conn.cursor()

        print("Checking for STT VAD columns in 'bots' table...")
        
        # Add stt_vad_threshold
        cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name='bots' AND column_name='stt_vad_threshold';")
        if not cur.fetchone():
            print("Adding 'stt_vad_threshold' column...")
            cur.execute("ALTER TABLE bots ADD COLUMN stt_vad_threshold FLOAT DEFAULT 0.5;")
        
        # Add stt_vad_min_speech_ms
        cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name='bots' AND column_name='stt_vad_min_speech_ms';")
        if not cur.fetchone():
            print("Adding 'stt_vad_min_speech_ms' column...")
            cur.execute("ALTER TABLE bots ADD COLUMN stt_vad_min_speech_ms INTEGER DEFAULT 250;")

        print("Migration complete successfully.")
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Migration FAILED: {e}")

if __name__ == "__main__":
    migrate()
