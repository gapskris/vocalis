from core.config import settings
import sys
import json
from loguru import logger

# Determine environment
ENV = settings.ENVIRONMENT.lower()
IS_PROD = ENV == "production"

def serialize(record):
    """Serialize loguru record to JSON string."""
    subset = {
        "timestamp": record["time"].isoformat(),
        "level": record["level"].name,
        "message": record["message"],
        "name": record["name"],
        "function": record["function"],
        "line": record["line"],
        "extra": record["extra"]
    }
    return json.dumps(subset)

import logging

class InterceptHandler(logging.Handler):
    """
    Default handler from python logging to loguru.
    Reference: https://loguru.readthedocs.io/en/stable/overview.html#entirely-compatible-with-standard-logging
    """
    def emit(self, record):
        # Get corresponding Loguru level if it exists
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        # Find caller from where originated the logged message
        frame, depth = logging.currentframe(), 2
        while frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())

def json_sink(message):
    """Safe JSON serializer for loguru production sink."""
    record = message.record
    try:
        # Build base log structure
        log_data = {
            "timestamp": record["time"].isoformat(),
            "level": record["level"].name,
            "message": record["message"],
            "module": record["name"],
            "function": record["function"],
            "line": record["line"],
            "exception": None
        }
        
        # Handle exceptions if present
        if record["exception"]:
            log_data["exception"] = {
                "type": record["exception"].type.__name__,
                "value": str(record["exception"].value),
                "traceback": True # Simplified for now
            }
            
        # Merge extra context if present, avoiding recursion with 'serialized'
        if record["extra"]:
            for k, v in record["extra"].items():
                if k != "serialized":
                    log_data[f"extra_{k}"] = str(v)
        
        sys.stdout.write(json.dumps(log_data) + "\n")
        sys.stdout.flush() # NFR-LOG-001: Ensure immediate terminal visibility in Windows
    except Exception as e:
        # Fallback to plain text if JSON fails to prevent logging from crashing the app
        sys.stdout.write(f"LOGGING_ERROR: {str(e)} | ORIGINAL_MSG: {record['message']}\n")
        sys.stdout.flush()

def setup_logging():
    """Configure loguru for the application environment."""
    # Remove default handler
    logger.remove()

    if IS_PROD:
        # Production: Structured JSON to stdout via custom sink
        logger.add(json_sink, level="INFO", enqueue=True)
    else:
        # Development: Colorized human-readable output
        logger.add(
            sys.stdout,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
            level="INFO",
            colorize=True,
            enqueue=True
        )


    # Intercept standard logging
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
    
    # Optional: specifically target uvicorn and other loud libraries
    for name in ["uvicorn", "uvicorn.error", "uvicorn.access", "fastapi", "sqlalchemy"]:
        _logger = logging.getLogger(name)
        _logger.handlers = [InterceptHandler()]
        _logger.propagate = False

    # File handler (optional, but good for persistence)
    logger.add(
        "logs/bff_{time:YYYY-MM-DD}.log",
        rotation="1 day",
        retention="30 days",
        level="INFO",
        enqueue=True,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
    )

__all__ = ["logger", "setup_logging"]
