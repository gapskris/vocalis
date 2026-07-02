import httpx
import json
from typing import Any, Dict, Optional, AsyncGenerator
from loguru import logger
import contextlib

class ServiceClientError(Exception):
    """Custom exception for service client errors"""
    def __init__(self, message: str, status_code: Optional[int] = None, response_body: Optional[str] = None):
        super().__init__(message)
        self.status_code = status_code
        self.response_body = response_body

class BaseServiceClient:
    """
    Base class for internal microservice clients.
    Handles authentication, standard error reporting, and logging.
    """
    def __init__(self, base_url: str, api_key: str, service_name: str):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.service_name = service_name
        self.headers = {
            "X-API-Key": self.api_key
        }

    async def _request(
        self, 
        method: str, 
        endpoint: str, 
        json_data: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        files: Optional[Any] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: float = 30.0
    ) -> Any:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        request_headers = {**self.headers, **(headers or {})}
        
        async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
            try:
                resp = await client.request(method, url, json=json_data, data=data, files=files, params=params, headers=request_headers)
                
                if resp.status_code >= 400:
                    logger.error(f"[{self.service_name}] {method} {endpoint} failed: {resp.status_code} - {resp.text}")
                    print(f"DEBUG_CLIENT: Raising error with status={resp.status_code}")
                    raise ServiceClientError(
                        f"{self.service_name} error: {resp.status_code}", 
                        status_code=resp.status_code, 
                        response_body=resp.text
                    )
                
                return resp.json()
            except ServiceClientError:
                # Re-raise our own errors directly
                raise
            except httpx.RequestError as exc:
                logger.error(f"[{self.service_name}] Connection error to {url}: {exc}")
                raise ServiceClientError(f"Connection to {self.service_name} failed: {str(exc)}")
            except Exception as e:
                logger.error(f"[{self.service_name}] Unexpected error: {e}")
                raise ServiceClientError(f"Unexpected error calling {self.service_name}: {str(e)}")

    async def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None, timeout: float = 30.0) -> Any:
        return await self._request("GET", endpoint, params=params, headers=headers, timeout=timeout)

    async def post(self, endpoint: str, json_data: Optional[Dict[str, Any]] = None, data: Optional[Dict[str, Any]] = None, files: Optional[Any] = None, params: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None, timeout: float = 30.0) -> Any:
        return await self._request("POST", endpoint, json_data=json_data, data=data, files=files, params=params, headers=headers, timeout=timeout)

    async def put(self, endpoint: str, json_data: Optional[Dict[str, Any]] = None, data: Optional[Dict[str, Any]] = None, files: Optional[Any] = None, params: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None, timeout: float = 30.0) -> Any:
        return await self._request("PUT", endpoint, json_data=json_data, data=data, files=files, params=params, headers=headers, timeout=timeout)

    @contextlib.asynccontextmanager
    async def stream(
        self, 
        method: str, 
        endpoint: str, 
        json_data: Optional[Dict[str, Any]] = None, 
        data: Optional[Dict[str, Any]] = None, 
        headers: Optional[Dict[str, str]] = None,
        timeout: float = 120.0
    ) -> AsyncGenerator[httpx.Response, None]:
        """Returns an async context manager for streaming"""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        request_headers = {**self.headers, **(headers or {})}
        
        async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
            async with client.stream(method, url, json=json_data, data=data, headers=request_headers) as response:
                if response.status_code >= 400:
                    await response.aread()
                    logger.error(f"[{self.service_name}] {method} {endpoint} failed: {response.status_code} - {response.text}")
                    raise ServiceClientError(
                        f"{self.service_name} error: {response.status_code}", 
                        status_code=response.status_code, 
                        response_body=response.text
                    )
                yield response
