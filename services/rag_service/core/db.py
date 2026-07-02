import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from loguru import logger
from dotenv import load_dotenv

# Load env from root
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../.env"))

# Get Database URL from environment
DATABASE_URL = os.getenv("DATABASE_URL")

# Global Engine and SessionLocal with Enterprise Pooling
# NFR-SCALE-003: Connection pooling & Fail-fast resilience
engine = None
SessionLocal = None

if DATABASE_URL:
    try:
        engine = create_engine(
            DATABASE_URL,
            pool_size=int(os.getenv("DB_POOL_SIZE", "20")),
            max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "30")),
            pool_pre_ping=True,
            pool_recycle=int(os.getenv("DB_POOL_RECYCLE", "1800")),
            pool_timeout=int(os.getenv("DB_POOL_TIMEOUT", "30")),
            connect_args={"connect_timeout": 5}
        )
        # Test connection
        with engine.connect() as conn:
            pass
        SessionLocal = sessionmaker(bind=engine)
        logger.info("[db] Global engine and session factory initialized with pooling.")
    except Exception as e:
        logger.error(f"[db] Failed to initialize global engine: {e}")

def update_datasource_status(data_source_id: int, status: str, error_message: str = None, source_name: str = None):
    """Update the status and optionally the name (title) of a DataSource."""
    if not SessionLocal or not data_source_id:
        logger.warning(f"[db] Skipping status update: SessionLocal={bool(SessionLocal)}, data_source_id={data_source_id}")
        return

    db = SessionLocal()
    try:
        if source_name:
            query = text("UPDATE data_sources SET status = :status, error_message = :error_message, source_name = :source_name WHERE id = :id")
            db.execute(query, {"status": status, "error_message": error_message, "source_name": source_name, "id": data_source_id})
        else:
            query = text("UPDATE data_sources SET status = :status, error_message = :error_message WHERE id = :id")
            db.execute(query, {"status": status, "error_message": error_message, "id": data_source_id})
        db.commit()
        logger.info(f"[db] Updated DataSource {data_source_id} to status='{status}'")
    except Exception as e:
        logger.error(f"[db] Failed to update DataSource {data_source_id} status: {e}")
        db.rollback()
    finally:
        db.close()

def update_connector_status(connector_id: int, status: str, error_message: str = None):
    """Update the last_sync_status and last_sync_at of a KnowledgeConnector."""
    if not SessionLocal or not connector_id:
        logger.warning(f"[db] Skipping status update: SessionLocal={bool(SessionLocal)}, connector_id={connector_id}")
        return

    from datetime import datetime
    db = SessionLocal()
    try:
        # Update knowledge_connectors
        query = text("UPDATE knowledge_connectors SET last_sync_status = :status, last_sync_at = :last_sync_at WHERE id = :id")
        db.execute(query, {
            "status": status, 
            "last_sync_at": datetime.utcnow(), 
            "id": connector_id
        })
        db.commit()
        logger.info(f"[db] Updated KnowledgeConnector {connector_id} to status='{status}'")
    except Exception as e:
        logger.error(f"[db] Failed to update KnowledgeConnector {connector_id} status: {e}")
        db.rollback()
    finally:
        db.close()

def get_bot_vertical_and_category(tenant_id_str: str, bot_name: str) -> tuple:
    """Queries the database to find the bot's vertical and category."""
    if not SessionLocal or not tenant_id_str:
        return "general", "general"

    db = SessionLocal()
    try:
        parts = tenant_id_str.split("_")
        if len(parts) >= 3 and parts[0] == "tenant" and "bot" in parts[2]:
            t_id = int(parts[1])
            b_idx = int(parts[2].replace("bot", ""))

            query = text("SELECT vertical, category FROM bots WHERE tenant_id = :t_id AND tenant_bot_index = :b_idx")
            res = db.execute(query, {"t_id": t_id, "b_idx": b_idx}).fetchone()
            if res:
                return res[0] or "general", res[1] or "general"

        query = text("SELECT vertical, category FROM bots WHERE name = :name")
        res = db.execute(query, {"name": bot_name}).fetchone()
        if res:
            return res[0] or "general", res[1] or "general"
    except Exception as e:
        logger.error(f"[db] Failed to fetch bot vertical/category: {e}")
    finally:
        db.close()
    return "general", "general"
