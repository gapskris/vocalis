from utils.logger import logger
from sqlalchemy import create_engine, text
from core.config import settings

DATABASE_URL = settings.DATABASE_URL

def migrate():
    engine = create_engine(DATABASE_URL)
    
    with engine.connect() as conn:
        logger.info("Checking messages table...")
        # Check if column exists in PostgreSQL
        res = conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='messages' AND column_name='rag_confidence'
        """))
        exists = res.fetchone()
        
        if not exists:
            logger.info("Adding rag_confidence column to messages table...")
            conn.execute(text("ALTER TABLE messages ADD COLUMN rag_confidence FLOAT"))
            conn.commit()
            logger.info("Successfully added rag_confidence column.")
        else:
            logger.info("rag_confidence column already exists.")

        # Source Transparency Migration
        res = conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='messages' AND column_name='data_source'
        """))
        if not res.fetchone():
            logger.info("Adding data_source to messages table...")
            conn.execute(text("ALTER TABLE messages ADD COLUMN data_source TEXT"))
            conn.commit()
            logger.info("Successfully added data_source column.")
        else:
            logger.info("data_source column already exists.")

        logger.info("Checking conversations table...")
        # Sarah Goal #2: Sentiment Analysis
        res = conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='conversations' AND column_name='sentiment'
        """))
        if not res.fetchone():
            logger.info("Adding sentiment to conversations table...")
            conn.execute(text("ALTER TABLE conversations ADD COLUMN sentiment TEXT"))
            conn.commit()
            logger.info("Successfully added sentiment column.")

        logger.info("Checking bots table...")
        res = conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='bots' AND column_name='api_key'
        """))
        exists = res.fetchone()
        
        if not exists:
            logger.info("Adding api_key column to bots table...")
            conn.execute(text("ALTER TABLE bots ADD COLUMN api_key TEXT"))
            conn.commit()
            logger.info("Successfully added api_key column.")
        else:
            logger.info("api_key column already exists.")

        # Marcus Goal #2: Published version pointer
        res = conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='bots' AND column_name='published_prompt_id'
        """))
        if not res.fetchone():
            logger.info("Adding published_prompt_id to bots table...")
            conn.execute(text("ALTER TABLE bots ADD COLUMN published_prompt_id INTEGER"))
            conn.commit()
            logger.info("Successfully added published_prompt_id column.")

        # Check tenants table for global_system_prompt
        logger.info("Checking tenants table...")
        res = conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='tenants' AND column_name='global_system_prompt'
        """))
        exists = res.fetchone()
        if not exists:
            logger.info("Adding global_system_prompt to tenants table...")
            conn.execute(text("ALTER TABLE tenants ADD COLUMN global_system_prompt TEXT"))
            conn.commit()
            logger.info("Successfully added global_system_prompt column.")
        else:
            logger.info("global_system_prompt column already exists in tenants.")

        # NFR-SEC-004: Tenant daily spend limits
        res = conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='tenants' AND column_name='daily_limit'
        """))
        if not res.fetchone():
            logger.info("Adding daily_limit to tenants table...")
            conn.execute(text("ALTER TABLE tenants ADD COLUMN daily_limit FLOAT DEFAULT 10.0"))
            conn.commit()
            logger.info("Successfully added daily_limit column.")

        # Phase 100 Analytics: Custom ROI modeling
        logger.info("Checking tenants table for ROI settings...")
        for col, col_type, default_val in [
            ("human_cost_per_query", "FLOAT", "5.25"),
            ("token_roi_multiplier", "FLOAT", "0.002")
        ]:
            res = conn.execute(text(f"""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='tenants' AND column_name='{col}'
            """))
            if not res.fetchone():
                logger.info(f"Adding {col} to tenants table...")
                conn.execute(text(f"ALTER TABLE tenants ADD COLUMN {col} {col_type} DEFAULT {default_val}"))
                conn.commit()
                logger.info(f"Successfully added {col} column.")

        # Check users table for email, password_hash, role, is_active, department
        logger.info("Checking users table...")
        for col, col_type in [
            ("email", "TEXT"), 
            ("password_hash", "TEXT"), 
            ("role", "TEXT"), 
            ("is_active", "INTEGER"), 
            ("department", "TEXT"),
            ("failed_login_attempts", "INTEGER DEFAULT 0"),
            ("lockout_until", "TIMESTAMP")
        ]:
            res = conn.execute(text(f"""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='users' AND column_name='{col}'
            """))
            if not res.fetchone():
                logger.info(f"Adding {col} to users table...")
                conn.execute(text(f"ALTER TABLE users ADD COLUMN {col} {col_type}"))
                conn.commit()
                logger.info(f"Successfully added {col} column.")

        # Stealth Mode Plus: Hides technical/infra details from Tenant Admins
        logger.info("Checking tenants table for is_stealth...")
        res = conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='tenants' AND column_name='is_stealth'
        """))
        if not res.fetchone():
            logger.info("Adding is_stealth to tenants table...")
            conn.execute(text("ALTER TABLE tenants ADD COLUMN is_stealth BOOLEAN DEFAULT TRUE"))
            conn.commit()
            logger.info("Successfully added is_stealth column.")
            # Check system_audit_logs table
        logger.info("Checking system_audit_logs table...")
        res = conn.execute(text("""
            SELECT count(*) FROM information_schema.tables WHERE table_name='system_audit_logs'
        """))
        if res.fetchone()[0] == 0:
            logger.info("Creating system_audit_logs table...")
            conn.execute(text("""
                CREATE TABLE system_audit_logs (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER REFERENCES users(id),
                    tenant_id INTEGER NOT NULL REFERENCES tenants(id),
                    action TEXT NOT NULL,
                    resource_type TEXT NOT NULL,
                    resource_id TEXT,
                    audit_metadata JSON,
                    ip_address TEXT,
                    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
                )
            """))
            conn.commit()
            logger.info("Successfully created system_audit_logs table.")
        else:
            logger.info("system_audit_logs table already exists.")

        # Priya Goal #1: Bot Permissions Table
        logger.info("Checking bot_permissions table...")
        res = conn.execute(text("SELECT count(*) FROM information_schema.tables WHERE table_name='bot_permissions'"))
        if res.fetchone()[0] == 0:
            logger.info("Creating bot_permissions table...")
            conn.execute(text("""
                CREATE TABLE bot_permissions (
                    id SERIAL PRIMARY KEY,
                    bot_id INTEGER NOT NULL REFERENCES bots(id) ON DELETE CASCADE,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    role TEXT NOT NULL,
                    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
                )
            """))
            conn.commit()
            logger.info("Successfully created bot_permissions table.")

        # Priya Goal #2: Usage Records Table
        logger.info("Checking usage_records table...")
        res = conn.execute(text("SELECT count(*) FROM information_schema.tables WHERE table_name='usage_records'"))
        if res.fetchone()[0] == 0:
            logger.info("Creating usage_records table...")
            conn.execute(text("""
                CREATE TABLE usage_records (
                    id SERIAL PRIMARY KEY,
                    tenant_id INTEGER NOT NULL REFERENCES tenants(id),
                    bot_id INTEGER REFERENCES bots(id),
                    date TEXT NOT NULL,
                    amount FLOAT NOT NULL DEFAULT 0.0,
                    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
                )
            """))
            conn.commit()
            logger.info("Successfully created usage_records table.")
        else:
            # Check if bot_id exists in usage_records (added in Phase 11)
            res = conn.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='usage_records' AND column_name='bot_id'
            """))
            if not res.fetchone():
                logger.info("Adding bot_id to usage_records table...")
                conn.execute(text("ALTER TABLE usage_records ADD COLUMN bot_id INTEGER REFERENCES bots(id)"))
                conn.commit()
                logger.info("Successfully added bot_id column.")

        # Marcus Goal #2: Prompt Versions Table
        logger.info("Checking bot_prompt_versions table...")
        res = conn.execute(text("SELECT count(*) FROM information_schema.tables WHERE table_name='bot_prompt_versions'"))
        if res.fetchone()[0] == 0:
            logger.info("Creating bot_prompt_versions table...")
            conn.execute(text("""
                CREATE TABLE bot_prompt_versions (
                    id SERIAL PRIMARY KEY,
                    bot_id INTEGER NOT NULL REFERENCES bots(id) ON DELETE CASCADE,
                    prompt_text TEXT NOT NULL,
                    version_label TEXT,
                    is_published BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
                )
            """))
            conn.commit()
            logger.info("Successfully created bot_prompt_versions table.")

        # A/B Testing: Ensure bot AB-test columns exist (added to model but migration was missing)
        logger.info("Checking bots table for A/B testing columns...")
        for col, col_type in [
            ("ab_test_enabled", "BOOLEAN DEFAULT FALSE"),
            ("variant_a_id", "INTEGER"),
            ("variant_b_id", "INTEGER"),
            ("variant_split", "FLOAT DEFAULT 0.5"),
        ]:
            res = conn.execute(text(f"""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_name='bots' AND column_name='{col}'
            """))
            if not res.fetchone():
                logger.info(f"Adding {col} to bots table...")
                conn.execute(text(f"ALTER TABLE bots ADD COLUMN {col} {col_type}"))
                conn.commit()
                logger.info(f"Successfully added {col} column.")

        logger.info("Checking tenant_trends table...")
        res = conn.execute(text("SELECT count(*) FROM information_schema.tables WHERE table_name='tenant_trends'"))
        if res.fetchone()[0] == 0:
            logger.info("Creating tenant_trends table...")
            conn.execute(text("""
                CREATE TABLE tenant_trends (
                    id SERIAL PRIMARY KEY,
                    tenant_id INTEGER NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
                    date TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    top_issues JSON,
                    gap_analysis TEXT,
                    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
                )
            """))
            conn.commit()
            logger.info("Successfully created tenant_trends table.")
        else:
            # Phase 100: Track source conversations for topic drill-down
            res = conn.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='tenant_trends' AND column_name='source_conversation_ids'
            """))
            if not res.fetchone():
                logger.info("Adding source_conversation_ids to tenant_trends table...")
                conn.execute(text("ALTER TABLE tenant_trends ADD COLUMN source_conversation_ids JSON"))
                conn.commit()
                logger.info("Successfully added source_conversation_ids column.")

        # Phase 100 Governance: Immutable Audit Ledger
        logger.info("Checking audit_ledger table...")
        res = conn.execute(text("SELECT count(*) FROM information_schema.tables WHERE table_name='audit_ledger'"))
        if res.fetchone()[0] == 0:
            logger.info("Creating audit_ledger table...")
            conn.execute(text("""
                CREATE TABLE audit_ledger (
                    id SERIAL PRIMARY KEY,
                    tenant_id INTEGER NOT NULL REFERENCES tenants(id),
                    actor_id INTEGER REFERENCES users(id),
                    action TEXT NOT NULL,
                    resource_type TEXT,
                    resource_id TEXT,
                    metadata_json JSON,
                    previous_hash TEXT,
                    current_hash TEXT NOT NULL,
                    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
                )
            """))
            conn.execute(text("CREATE INDEX idx_audit_ledger_tenant ON audit_ledger(tenant_id)"))
            conn.execute(text("CREATE INDEX idx_audit_ledger_action ON audit_ledger(action)"))
            conn.execute(text("CREATE INDEX idx_audit_ledger_hash ON audit_ledger(current_hash)"))
            conn.commit()
            logger.info("Successfully created audit_ledger table.")
        else:
            logger.info("audit_ledger table already exists.")

        # Phase 105: Enterprise A/B Testing
        logger.info("Checking bots table for A/B testing columns...")
        for col, col_type in [
            ("ab_test_enabled", "BOOLEAN DEFAULT FALSE"),
            ("variant_a_id", "INTEGER REFERENCES bot_prompt_versions(id)"),
            ("variant_b_id", "INTEGER REFERENCES bot_prompt_versions(id)"),
            ("variant_split", "FLOAT DEFAULT 0.5")
        ]:
            res = conn.execute(text(f"""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='bots' AND column_name='{col}'
            """))
            if not res.fetchone():
                logger.info(f"Adding {col} to bots table...")
                conn.execute(text(f"ALTER TABLE bots ADD COLUMN {col} {col_type}"))
                conn.commit()
                logger.info(f"Successfully added {col} column.")

        logger.info("Checking conversations table for A/B testing columns...")
        res = conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='conversations' AND column_name='prompt_version_id'
        """))
        if not res.fetchone():
            logger.info("Adding prompt_version_id to conversations table...")
            conn.execute(text("ALTER TABLE conversations ADD COLUMN prompt_version_id INTEGER REFERENCES bot_prompt_versions(id)"))
            conn.commit()
            logger.info("Successfully added prompt_version_id column.")

if __name__ == "__main__":
    migrate()
