import os
from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader
from loguru import logger

# Define the header name
API_KEY_HEADER_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_HEADER_NAME, auto_error=True)

def get_api_key(api_key_header: str = Security(api_key_header)):
    """Retrieve and validate the API Key from the header."""
    from .config import settings
    valid_key = settings.RAG_API_KEY
    
    if api_key_header != valid_key:
        logger.warning(f"[Security] Invalid API Key attempt: {api_key_header[:3]}***")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Could not validate credentials",
        )
    return api_key_header
