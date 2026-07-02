"""
Input validation utilities for file uploads and URLs.
Prevents SSRF, file upload attacks, and other injection vulnerabilities.
"""
from typing import Optional, List
from fastapi import UploadFile, HTTPException
from urllib.parse import urlparse
import os

# Allowed file extensions (whitelist)
ALLOWED_FILE_EXTENSIONS = {
    '.pdf', '.docx', '.doc', '.txt', '.html', '.htm',
    '.xlsx', '.xls', '.csv', '.md', '.json'
}

# Maximum file size (50MB)
MAX_FILE_SIZE = 50 * 1024 * 1024

# Allowed URL schemes
ALLOWED_URL_SCHEMES = {'http', 'https'}

# Blocked hosts (prevent SSRF to internal networks)
BLOCKED_HOSTS = {
    'localhost', '127.0.0.1', '0.0.0.0',
    '10.', '172.16.', '172.17.', '172.18.', '172.19.',
    '172.20.', '172.21.', '172.22.', '172.23.', '172.24.',
    '172.25.', '172.26.', '172.27.', '172.28.', '172.29.',
    '172.30.', '172.31.', '192.168.', '169.254.'
}

def validate_file_upload(file: UploadFile) -> None:
    """
    Validate uploaded file for security.
    
    Args:
        file: Uploaded file object
        
    Raises:
        HTTPException: If validation fails
    """
    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # Check file extension
    _, ext = os.path.splitext(file.filename.lower())
    if ext not in ALLOWED_FILE_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{ext}' not allowed. Allowed types: {', '.join(ALLOWED_FILE_EXTENSIONS)}"
        )
    
    # Check file size (if available)
    if hasattr(file, 'size') and file.size:
        if file.size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size: {MAX_FILE_SIZE / 1024 / 1024}MB"
            )

def validate_url(url: str) -> None:
    """
    Validate URL to prevent SSRF attacks.
    
    Args:
        url: URL to validate
        
    Raises:
        HTTPException: If validation fails
    """
    if not url or not url.strip():
        raise HTTPException(status_code=400, detail="No URL provided")
    
    try:
        parsed = urlparse(url)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid URL format")
    
    # Check scheme
    if parsed.scheme not in ALLOWED_URL_SCHEMES:
        raise HTTPException(
            status_code=400,
            detail=f"URL scheme '{parsed.scheme}' not allowed. Use http or https"
        )
    
    # Check for blocked hosts (SSRF prevention)
    hostname = parsed.hostname or parsed.netloc
    if not hostname:
        raise HTTPException(status_code=400, detail="URL must have a valid hostname")
    
    hostname_lower = hostname.lower()
    
    # Check exact matches
    if hostname_lower in BLOCKED_HOSTS:
        raise HTTPException(
            status_code=400,
            detail="Access to internal/private networks is not allowed"
        )
    
    # Check IP prefixes
    for blocked in BLOCKED_HOSTS:
        if blocked.endswith('.') and hostname_lower.startswith(blocked):
            raise HTTPException(
                status_code=400,
                detail="Access to internal/private networks is not allowed"
            )

def sanitize_error_message(error: Exception, include_details: bool = False) -> str:
    """
    Sanitize error messages to prevent information leakage.
    
    Args:
        error: Exception object
        include_details: Whether to include detailed error info (dev mode only)
        
    Returns:
        Sanitized error message
    """
    if include_details:
        return str(error)
    
    # Generic messages for production
    error_type = type(error).__name__
    
    if "connection" in str(error).lower():
        return "Service temporarily unavailable. Please try again later."
    elif "timeout" in str(error).lower():
        return "Request timed out. Please try again."
    elif "authentication" in str(error).lower() or "unauthorized" in str(error).lower():
        return "Authentication failed. Please check your credentials."
    else:
        return f"An error occurred while processing your request. ({error_type})"
