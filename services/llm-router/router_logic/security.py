import os
from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader
from loguru import logger

# Define the header name
API_KEY_HEADER_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_HEADER_NAME, auto_error=True)

def get_api_key(api_key_header: str = Security(api_key_header)):
    """Retrieve and validate the API Key from the header."""
    # Retrieve valid key from env
    # Defaulting to a dev key if not set to prevent lockout during dev
    valid_key = os.getenv("LLM_ROUTER_API_KEY", "dev-secret-key")
    
    if api_key_header != valid_key:
        logger.warning(f"[Security] Invalid API Key attempt: {api_key_header[:3]}***")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Could not validate credentials",
        )
    return api_key_header

async def check_budget(api_key: str = Security(api_key_header)):
    """Global budget guard for LLM Router."""
    # In a real environment, this would verify the usage credits for the tenant
    return True
