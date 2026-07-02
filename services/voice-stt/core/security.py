import os
from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader
from utils.logger import logger


# Define the header name
API_KEY_HEADER_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_HEADER_NAME, auto_error=True)

def get_api_key(api_key_header: str = Security(api_key_header)):
    """Retrieve and validate the API Key from the header."""
    # Retrieve valid key from env
    # For Voice services, we use the LLM_ROUTER_API_KEY as the gatekeeper key
    # or a dedicated VOICE_API_KEY if defined.
    valid_key = os.getenv("VOICE_API_KEY") or os.getenv("LLM_ROUTER_API_KEY", "dev-secret-key")
    
    if api_key_header != valid_key:
        logger.warning(f"[Security] Invalid API Key attempt: {api_key_header[:3]}***")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Could not validate voice credentials"
        )
    return api_key_header
