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

class SlackConnector(BaseConnector):
    """Connector for Slack workspace ingestion."""
    
    def validate_config(self, source_config: Dict[str, Any]) -> bool:
        return "slack_token" in source_config and "assistant_id" in source_config

    async def sync(self, source_config: Dict[str, Any]) -> Dict[str, Any]:
        token = source_config["slack_token"]
        assistant_id = source_config["assistant_id"]
        connector_id = source_config.get("connector_id")
        
        logger.info(f"[SlackConnector] Starting sync for tenant: {assistant_id}")
        stats = {"added": 0, "errors": 0}
        
        try:
            channels = await self._list_channels(token)
            splitter = get_text_splitter()
            all_docs = []
            
            for channel in channels:
                channel_id = channel['id']
                channel_name = channel['name']
                messages = await self._fetch_messages(token, channel_id)
                
                for msg in messages:
                    if 'text' in msg and msg['text'].strip():
                        doc_text = f"[{channel_name}] {msg['text']}"
                        chunks = splitter.split_text(doc_text)
                        for chunk in chunks:
                            all_docs.append(Document(
                                page_content=chunk,
                                metadata={
                                    "source": "slack",
                                    "channel": channel_name,
                                    "ts": msg['ts'],
                                    "connector_id": connector_id
                                }
                            ))
            
            if all_docs:
                config = load_config(assistant_id)
                client = get_qdrant_client(config)
                collection = os.getenv("QDRANT_COLLECTION", settings.QDRANT_COLLECTION)
                await asyncio.to_thread(
                    add_hybrid_documents,
                    client,
                    collection,
                    all_docs,
                    assistant=assistant_id
                )
                stats["added"] = len(all_docs)
                
            return stats
            
        except Exception as e:
            logger.error(f"[SlackConnector] Error: {e}")
            stats["errors"] = 1
            return stats

    async def _list_channels(self, token: str) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://slack.com/api/conversations.list",
                headers={"Authorization": f"Bearer {token}"},
                params={"types": "public_channel", "limit": 20}
            )
            data = resp.json()
            return data.get("channels", []) if data.get("ok") else []

    async def _fetch_messages(self, token: str, channel_id: str) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://slack.com/api/conversations.history",
                headers={"Authorization": f"Bearer {token}"},
                params={"channel": channel_id, "limit": 50}
            )
            data = resp.json()
            return data.get("messages", []) if data.get("ok") else []
