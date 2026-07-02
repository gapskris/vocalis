import sqlite3
import os

def forensic_check():
    db_paths = ['vocalis.db', 'vocalisapp.db', 'truechat.db', 'services/bff/vocalis.db', 'services/bff/vocalisapp.db']
    found_db = None
    for path in db_paths:
        if os.path.exists(path):
            found_db = path
            break
    
    if not found_db:
        print("ERROR: No database file found.")
        return

    print(f"Forensic Audit on: {found_db}")
    conn = sqlite3.connect(found_db)
    cursor = conn.cursor()

    # Check Bot table
    try:
        cursor.execute("PRAGMA table_info(bot)")
        columns = [c[1] for c in cursor.fetchall()]
        print(f"Columns in 'bot' table: {columns}")
        
        if 'voice_barge_in_enabled' in columns:
            print("SUCCESS: voice_barge_in_enabled column exists.")
            cursor.execute("SELECT id, name, voice_barge_in_enabled FROM bot LIMIT 10")
            rows = cursor.fetchall()
            print("Sample records (ID, Name, Barge-in Enabled):")
            for r in rows:
                print(f"  - {r}")
        else:
            print("FAILURE: voice_barge_in_enabled column MISSING.")
            
    except Exception as e:
        print(f"Audit Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    forensic_check()
