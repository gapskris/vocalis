from typing import List, Dict, Any
from loguru import logger
from langchain_core.documents import Document
from .base import BaseConnector
import os
import indexer
from core.vector_store import add_hybrid_documents, get_qdrant_client

class DocsConnector(BaseConnector):
    def validate_config(self, config: Dict[str, Any]):
        if not config.get("assistant_id"):
            raise ValueError("assistant_id is required")
        if not config.get("platform"):
            raise ValueError("platform is required")

    async def sync(self, config: Dict[str, Any]):
        platform = config.get("platform")
        source_id = config.get("source_id", "General")
        assistant_id = config.get("assistant_id")
        
        logger.info(f"Syncing docs from {platform} (Source/Space: {source_id})")
        
        # Placeholder: Ingest pages from Confluence or cards from Trello/Asana
        dummy_docs = [
            Document(
                page_content=f"Document from {platform} ({source_id}): Internal Wiki Page regarding Security Compliance 2024. All employees must complete training by Q3.",
                metadata={
                    "source": f"{platform}_docs",
                    "tenant_id": assistant_id,
                    "type": "document",
                    "title": "Security Compliance 2024",
                    "connector_id": config.get("connector_id")
                }
            ),
            Document(
                page_content=f"Task Card from {platform} ({source_id}): Roadmap Feature - Advanced Analytics Dashboard. Objectives: Visualize sentiment trends and topic gaps efficiently.",
                metadata={
                    "source": f"{platform}_docs",
                    "tenant_id": assistant_id,
                    "type": "task",
                    "title": "Roadmap: Analytics",
                    "connector_id": config.get("connector_id")
                }
            )
        ]
        
        if dummy_docs:
            config = indexer.load_config(assistant_id)
            client = get_qdrant_client(config)
            collection = os.getenv("QDRANT_COLLECTION", "nomic_hybrid")
            add_hybrid_documents(client, collection, dummy_docs, assistant=assistant_id)
            logger.info(f"Successfully indexed {len(dummy_docs)} doc chunks for {assistant_id}")
            
        return {"status": "success", "indexed_count": len(dummy_docs)}
