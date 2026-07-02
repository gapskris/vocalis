from typing import List, Optional, Dict, Any
import asyncio
from langchain_core.documents import Document
from loguru import logger

from .base import BaseConnector
import os
from ..vector_store import add_hybrid_documents, get_qdrant_client
from ..config import settings
from ..config import load_config

class WhatsAppConnector(BaseConnector):
    """Connector for WhatsApp Business API ingestion."""
    
    def validate_config(self, source_config: Dict[str, Any]) -> bool:
        return "whatsapp_token" in source_config and "assistant_id" in source_config

    async def sync(self, source_config: Dict[str, Any]) -> Dict[str, Any]:
        assistant_id = source_config["assistant_id"]
        logger.info(f"[WhatsAppConnector] Syncing for tenant: {assistant_id}")
        
        # In a real scenario, this would poll an archive or process cached webhook events.
        # For now, we return a system status document to confirm connection.
        doc = Document(
            page_content="WhatsApp synchronization active. Listening for real-time messages via Meta Webhooks.",
            metadata={"source": "whatsapp", "status": "active"}
        )
        
        config = load_config(assistant_id)
        client = get_qdrant_client(config)
        collection = os.getenv("QDRANT_COLLECTION", settings.QDRANT_COLLECTION)
        await asyncio.to_thread(add_hybrid_documents, client, collection, [doc], assistant=assistant_id)
        
        return {"added": 1, "errors": 0}
