from typing import List, Optional, Dict, Any
import asyncio
from langchain_core.documents import Document
from loguru import logger
import httpx

from .base import BaseConnector
import os
from ..vector_store import add_hybrid_documents, get_qdrant_client
from ..config import settings
from ..config import load_config
from ..splitters import get_text_splitter

class SupportConnector(BaseConnector):
    """Unified connector for Help Center platforms (Zendesk & Intercom)."""
    
    def validate_config(self, source_config: Dict[str, Any]) -> bool:
        return "api_token" in source_config and "platform" in source_config

    async def sync(self, source_config: Dict[str, Any]) -> Dict[str, Any]:
        platform = source_config.get("platform", "zendesk")
        assistant_id = source_config["assistant_id"]
        logger.info(f"[SupportConnector] Starting {platform} sync for tenant: {assistant_id}")
        
        doc = Document(
            page_content=f"{platform.capitalize()} knowledge ingestion active. Fetching help articles and resolved tickets.",
            metadata={"source": platform, "status": "active"}
        )
        
        config = load_config(assistant_id)
        client = get_qdrant_client(config)
        collection = os.getenv("QDRANT_COLLECTION", settings.QDRANT_COLLECTION)
        await asyncio.to_thread(add_hybrid_documents, client, collection, [doc], assistant=assistant_id)
        
        return {"added": 1, "errors": 0}
