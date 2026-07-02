import sys
import os
import json
import logging
from loguru import logger

def setup_logging(service_name: str = "rag-service"):
    """
    Standardized Loguru setup for RAG service.
    Intercepts standard logging and routes it to Loguru.
    """
    # 1. Clear default handlers
    logger.remove()

    # 2. Add colorized console sink
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO",
        colorize=True
    )

    # 3. Intercept standard logging
    class InterceptHandler(logging.Handler):
        def emit(self, record):
            try:
                level = logger.level(record.levelname).name
            except ValueError:
                level = record.levelno

            frame, depth = logging.currentframe(), 2
            while frame.f_code.co_filename == logging.__file__:
                frame = frame.f_back
                depth += 1

            logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())

    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)

    # 4. Silence noisy loggers
    for name in ["uvicorn", "uvicorn.error", "uvicorn.access", "fastapi", "qdrant_client", "langchain"]:
        logging.getLogger(name).handlers = [InterceptHandler()]
        logging.getLogger(name).propagate = False

    logger.info(f"Logging standardized for {service_name}")

__all__ = ["logger", "setup_logging"]
