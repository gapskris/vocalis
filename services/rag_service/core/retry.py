"""
Retry logic with exponential backoff for RAG Service.
Used for Qdrant operations and embedding generation.
"""
import asyncio
from typing import Callable, Any, TypeVar
from loguru import logger

T = TypeVar('T')

async def retry_async(
    func: Callable[..., Any],
    *args,
    retries: int = 3,
    base_delay: float = 0.5,
    **kwargs
) -> Any:
    """
    Retry an async function with exponential backoff.
    
    Args:
        func: Async function to retry
        *args: Positional arguments for func
        retries: Number of retry attempts (default: 3)
        base_delay: Base delay in seconds (default: 0.5)
        **kwargs: Keyword arguments for func
    
    Returns:
        Result from successful call
        
    Raises:
        Last exception if all retries fail
    """
    last_exception = None
    
    for attempt in range(retries + 1):
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            last_exception = e
            if attempt < retries:
                delay = base_delay * (2 ** attempt)
                logger.warning(
                    f"[Retry] Attempt {attempt + 1}/{retries + 1} failed: {str(e)}. "
                    f"Retrying in {delay}s..."
                )
                await asyncio.sleep(delay)
            else:
                logger.error(
                    f"[Retry] All {retries + 1} attempts failed. Last error: {str(e)}"
                )
    
    raise last_exception

def retry_sync(
    func: Callable[..., T],
    *args,
    retries: int = 3,
    base_delay: float = 0.5,
    **kwargs
) -> T:
    """
    Retry a synchronous function with exponential backoff.
    
    Args:
        func: Synchronous function to retry
        *args: Positional arguments for func
        retries: Number of retry attempts (default: 3)
        base_delay: Base delay in seconds (default: 0.5)
        **kwargs: Keyword arguments for func
    
    Returns:
        Result from successful call
        
    Raises:
        Last exception if all retries fail
    """
    import time
    last_exception = None
    
    for attempt in range(retries + 1):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            last_exception = e
            if attempt < retries:
                delay = base_delay * (2 ** attempt)
                logger.warning(
                    f"[Retry] Attempt {attempt + 1}/{retries + 1} failed: {str(e)}. "
                    f"Retrying in {delay}s..."
                )
                time.sleep(delay)
            else:
                logger.error(
                    f"[Retry] All {retries + 1} attempts failed. Last error: {str(e)}"
                )
    
    raise last_exception
