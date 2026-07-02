"""
Database migrations for Vocalis Super Admin feature.
This script handles creating and managing database schema changes.

Usage:
  python migrations.py init              # Initialize migration system
  python migrations.py create <name>     # Create new migration
  python migrations.py up                # Apply pending migrations
  python migrations.py down              # Rollback last migration
  python migrations.py status            # Show migration status
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path
import importlib.util

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import engine, Base
from models import User, Bot, Tenant, Conversation, Message, DataSource, ConversationFeedback
from utils.logger import logger


MIGRATIONS_DIR = Path(__file__).parent / 'migrations'
MIGRATIONS_HISTORY_FILE = MIGRATIONS_DIR / '.migration_history.json'


def ensure_migrations_dir():
    """Create migrations directory if it doesn't exist"""
    MIGRATIONS_DIR.mkdir(exist_ok=True)
    if not MIGRATIONS_HISTORY_FILE.exists():
        with open(MIGRATIONS_HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump([], f)


def get_migration_history():
    """Load migration history"""
    if not MIGRATIONS_HISTORY_FILE.exists():
        return []
    with open(MIGRATIONS_HISTORY_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_migration_history(history):
    """Save migration history"""
    with open(MIGRATIONS_HISTORY_FILE, 'w', encoding='utf-8') as f:
        json.dump(history, f, indent=2)


def load_migration_module(migration_file):
    """Load migration module dynamically"""
    spec = importlib.util.spec_from_file_location(
        migration_file.stem,
        migration_file
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def init_migrations():
    """Initialize the migration system with default migrations"""
    print("Initializing migration system...")
    ensure_migrations_dir()
    
    # Create init migration
    init_migration_file = MIGRATIONS_DIR / '001_initial_schema.py'
    if not init_migration_file.exists():
        with open(init_migration_file, 'w', encoding='utf-8') as f:
            f.write('''"""
Initial schema migration - Create all base tables
"""

def up(engine):
    """Apply migration"""
    from models import Base
    Base.metadata.create_all(bind=engine)
    print("Created initial schema")

def down(engine):
    """Rollback migration"""
    from models import Base
    Base.metadata.drop_all(bind=engine)
    print("Dropped initial schema")
''')
        print("Created initial migration: 001_initial_schema.py")
    
    # Create super admin migration
    super_admin_migration = MIGRATIONS_DIR / '002_add_super_admin_role.py'
    if not super_admin_migration.exists():
        with open(super_admin_migration, 'w', encoding='utf-8') as f:
            f.write('''"""
Migration: Add Super Admin role and conversation feedback table
"""

def up(engine):
    """Apply migration"""
    from sqlalchemy import text
    
    with engine.connect() as conn:
        # Add role column to user table (if not exists)
        try:
            conn.execute(text("""
                ALTER TABLE "user" ADD COLUMN role VARCHAR(50) DEFAULT 'user'
            """))
            conn.commit()
            print("Added 'role' column to user table")
        except Exception as e:
            if "already exists" not in str(e):
                print(f"Error adding role column: {e}")
            conn.rollback()
        
        # Add is_active column to user table (if not exists)
        try:
            conn.execute(text("""
                ALTER TABLE "user" ADD COLUMN is_active INTEGER DEFAULT 1
            """))
            conn.commit()
            print("Added 'is_active' column to user table")
        except Exception as e:
            if "already exists" not in str(e):
                print(f"Error adding is_active column: {e}")
            conn.rollback()
        
        # Create conversation_feedback table
        try:
            conn.execute(text("""
                CREATE TABLE conversation_feedback (
                    id SERIAL PRIMARY KEY,
                    conversation_id INTEGER NOT NULL,
                    feedback_by INTEGER,
                    rating INTEGER,
                    comment TEXT,
                    quality_score FLOAT,
                    issues TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (conversation_id) REFERENCES conversation(id),
                    FOREIGN KEY (feedback_by) REFERENCES "user"(id)
                )
            """))
            conn.execute(text("CREATE INDEX idx_conversation_feedback_conversation_id ON conversation_feedback(conversation_id)"))
            conn.execute(text("CREATE INDEX idx_conversation_feedback_feedback_by ON conversation_feedback(feedback_by)"))
            conn.commit()
            print("Created conversation_feedback table")
        except Exception as e:
            if "already exists" not in str(e):
                print(f"Error creating feedback table: {e}")
            conn.rollback()

def down(engine):
    """Rollback migration"""
    from sqlalchemy import text
    
    with engine.connect() as conn:
        try:
            conn.execute(text("DROP TABLE IF EXISTS conversation_feedback"))
            conn.commit()
            print("Dropped conversation_feedback table")
        except Exception as e:
            print(f"Error dropping feedback table: {e}")
            conn.rollback()
''')
        print("Created super admin migration: 002_add_super_admin_role.py")
    
    print("Migration system initialized")


def create_migration(name):
    """Create a new migration file"""
    ensure_migrations_dir()
    
    # Get all existing migrations and find next number
    migrations = sorted(MIGRATIONS_DIR.glob('*.py'))
    next_num = len([m for m in migrations if m.name != '.migration_history.json']) + 1
    
    filename = f"{next_num:03d}_{name}.py"
    migration_file = MIGRATIONS_DIR / filename
    
    if migration_file.exists():
        print(f"ERROR: Migration {filename} already exists")
        return
    
    with open(migration_file, 'w', encoding='utf-8') as f:
        f.write(f'''"""
Migration: {name}
"""

def up(engine):
    """Apply migration"""
    # TODO: Implement migration logic
    print("Applied migration: {name}")

def down(engine):
    """Rollback migration"""
    # TODO: Implement rollback logic
    print("Rolled back migration: {name}")
''')
    
    print(f"Created migration: {filename}")


def apply_migrations():
    """Apply all pending migrations"""
    ensure_migrations_dir()
    history = get_migration_history()
    applied_names = {m['name'] for m in history if m['applied']}
    
    # Get all migration files
    migrations = sorted([f for f in MIGRATIONS_DIR.glob('*.py') if f.name != '.migration_history.json'])
    
    if not migrations:
        print("No migrations found")
        return
    
    print("Applying migrations...")
    for migration_file in migrations:
        migration_name = migration_file.stem
        
        if migration_name not in applied_names:
            try:
                module = load_migration_module(migration_file)
                
                if hasattr(module, 'up'):
                    module.up(engine)
                    print(f"   Applied {migration_name}")
                else:
                    print(f"   ERROR: Migration {migration_name} has no 'up' function")
                    continue
                
                # Record in history
                history.append({
                    'name': migration_name,
                    'applied': True,
                    'applied_at': datetime.utcnow().isoformat()
                })
            except Exception as e:
                print(f"   ERROR applying {migration_name}: {e}")
                break
    
    save_migration_history(history)


def rollback_migration():
    """Rollback the last applied migration"""
    ensure_migrations_dir()
    history = get_migration_history()
    
    # Find last applied migration
    applied_migrations = [m for m in history if m['applied']]
    if not applied_migrations:
        print("No migrations to rollback")
        return
    
    last_migration = applied_migrations[-1]
    migration_file = MIGRATIONS_DIR / f"{last_migration['name']}.py"
    
    if not migration_file.exists():
        print(f"ERROR: Migration file not found: {migration_file}")
        return
    
    try:
        module = load_migration_module(migration_file)
        
        if hasattr(module, 'down'):
            module.down(engine)
            print(f"Rolled back {last_migration['name']}")
        else:
            print(f"ERROR: Migration {last_migration['name']} has no 'down' function")
            return
        
        # Remove from history
        history = [m for m in history if m['name'] != last_migration['name']]
        save_migration_history(history)
    except Exception as e:
        print(f"ERROR rolling back migration: {e}")


def show_status():
    """Show migration status"""
    ensure_migrations_dir()
    history = get_migration_history()
    
    migrations = sorted([f for f in MIGRATIONS_DIR.glob('*.py') if f.name != '.migration_history.json'])
    applied_names = {m['name'] for m in history if m['applied']}
    
    if not migrations:
        print("No migrations found")
        return
    
    print("Migration Status:")
    print("================")
    for migration_file in migrations:
        migration_name = migration_file.stem
        status = '[OK] APPLIED' if migration_name in applied_names else '[PENDING] PENDING'
        print(f"{migration_name:40} {status}")


def main():
    """Main entry point"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python migrations.py <command>")
        print("Commands: init, create, up, down, status")
        return
    
    command = sys.argv[1]
    
    if command == 'init':
        init_migrations()
    elif command == 'create':
        if len(sys.argv) < 3:
            print("Usage: python migrations.py create <migration_name>")
            return
        create_migration(sys.argv[2])
    elif command == 'up':
        apply_migrations()
    elif command == 'down':
        rollback_migration()
    elif command == 'status':
        show_status()
    else:
        print(f"Unknown command: {command}")


if __name__ == '__main__':
    main()
