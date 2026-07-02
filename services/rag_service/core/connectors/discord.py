from typing import List, Dict, Any
from loguru import logger
from langchain_core.documents import Document
from .base import BaseConnector
import os
import indexer
from core.vector_store import add_hybrid_documents, get_qdrant_client

class DiscordConnector(BaseConnector):
    def validate_config(self, config: Dict[str, Any]):
        if not config.get("assistant_id"):
            raise ValueError("assistant_id is required")
        if not config.get("discord_token"):
            raise ValueError("discord_token is required")

    async def sync(self, config: Dict[str, Any]):
        assistant_id = config.get("assistant_id")
        channels = config.get("channels", "")
        
        logger.info(f"Syncing Discord messages for channels: {channels}")
        
        # Placeholder: Fetch history from Discord channels using discord_token
        dummy_docs = [
            Document(
                page_content=f"Discord message: New bug report found in #general-support. Related to OAuth flow.",
                metadata={
                    "source": "discord",
                    "tenant_id": assistant_id,
                    "type": "chat",
                    "channel": "general-support",
                    "connector_id": config.get("connector_id")
                }
            ),
            Document(
                page_content=f"Discord community announcement: v2.0-beta is now live. New features include improved RAG accuracy.",
                metadata={
                    "source": "discord",
                    "tenant_id": assistant_id,
                    "type": "chat",
                    "channel": "announcements",
                    "connector_id": config.get("connector_id")
                }
            )
        ]
        
        if dummy_docs:
            config = indexer.load_config(assistant_id)
            client = get_qdrant_client(config)
            collection = os.getenv("QDRANT_COLLECTION", "nomic_hybrid")
            add_hybrid_documents(client, collection, dummy_docs, assistant=assistant_id)
            logger.info(f"Successfully indexed {len(dummy_docs)} Discord messages for {assistant_id}")
            
        return {"status": "success", "indexed_count": len(dummy_docs)}
