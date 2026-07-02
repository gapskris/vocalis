from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import OperationalError
from utils.logger import logger
import time
from core.config import settings

DATABASE_URL = settings.DATABASE_URL
if settings.TEST_MODE:
    DATABASE_URL = "sqlite:///./test_vocalis.db"
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    # Enterprise Strategy: Exponential Backoff Retry
    max_retries = 5
    retry_interval = 2 # seconds
    engine = None
    
    for attempt in range(max_retries):
        try:
            temp_engine = create_engine(
                DATABASE_URL,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                pool_pre_ping=True,
                pool_recycle=settings.DB_POOL_RECYCLE,
                pool_timeout=settings.DB_POOL_TIMEOUT,
                connect_args={"connect_timeout": 5}
            )
            # Test the connection immediately (Enterprise Mode)
            with temp_engine.connect() as conn:
                pass
            engine = temp_engine
            logger.info(f"[Database] Successfully connected to PostgreSQL (Attempt {attempt + 1})")
            break
        except (OperationalError, Exception) as e:
            if attempt < max_retries - 1:
                wait_time = retry_interval * (2 ** attempt)
                logger.warning(f"[Database] Connection failed. Retrying in {wait_time}s... ({attempt + 1}/{max_retries})")
                time.sleep(wait_time)
            else:
                logger.critical(f"[CRITICAL] Database unreachable after {max_retries} attempts. URL: {DATABASE_URL}")
                raise RuntimeError(f"Could not connect to primary database: {e}")

if not engine:
    raise RuntimeError("Database engine initialization failed.")

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Create all database tables if they don't exist"""
    # Import models to ensure they're registered with Base
    import models
    _ = models  # Satisfy pyflakes
    Base.metadata.create_all(bind=engine)

