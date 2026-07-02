import sqlite3
import os

def migrate():
    # Detect DB path - explicitly check multiple common locations in CWD
    dbs = ["vocalis.db", "vocalisapp.db", "truechat.db"]
    target_db = None
    for db in dbs:
        if os.path.exists(db):
            target_db = db
            break
    
    if not target_db:
        print(f"Error: Database file not found in {os.getcwd()}. Checked: {dbs}")
        return

    print(f"Migrating database: {target_db}")
    conn = sqlite3.connect(target_db)
    cursor = conn.cursor()

    try:
        # Check if column exists
        cursor.execute("PRAGMA table_info(bots)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if "voice_barge_in_enabled" not in columns:
            print("Adding 'voice_barge_in_enabled' column to 'bots' table...")
            cursor.execute("ALTER TABLE bots ADD COLUMN voice_barge_in_enabled BOOLEAN DEFAULT 1")
            conn.commit()
            print("Migration successful.")
        else:
            print("Column 'voice_barge_in_enabled' already exists. Skipping.")
            
    except Exception as e:
        print(f"Migration failed: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    migrate()
