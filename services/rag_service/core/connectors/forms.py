from typing import List, Dict, Any
from loguru import logger
from langchain_core.documents import Document
from .base import BaseConnector
import os
import indexer
from core.vector_store import add_hybrid_documents, get_qdrant_client

class FormsConnector(BaseConnector):
    def validate_config(self, config: Dict[str, Any]):
        if not config.get("assistant_id"):
            raise ValueError("assistant_id is required")
        if not config.get("platform"):
            raise ValueError("platform is required")
        if not config.get("form_id"):
            raise ValueError("form_id is required")

    async def sync(self, config: Dict[str, Any]):
        platform = config.get("platform")
        form_id = config.get("form_id")
        assistant_id = config.get("assistant_id")
        
        logger.info(f"Syncing form submissions from {platform} (Form: {form_id})")
        
        # Placeholder: Ingest submissions from Typeform or Google Forms
        dummy_docs = [
            Document(
                page_content=f"Form response from {platform} ({form_id}): Customer satisfaction survey - Score: 9/10, Feedback: 'The AI responses are incredibly fast and accurate.'",
                metadata={
                    "source": f"{platform}_form",
                    "tenant_id": assistant_id,
                    "type": "form_response",
                    "form_id": form_id,
                    "connector_id": config.get("connector_id")
                }
            ),
            Document(
                page_content=f"Form response from {platform} ({form_id}): Product market research - Interests: AI Automation, Voice Pipelines, SaaS Integration.",
                metadata={
                    "source": f"{platform}_form",
                    "tenant_id": assistant_id,
                    "type": "form_response",
                    "form_id": form_id,
                    "connector_id": config.get("connector_id")
                }
            )
        ]
        
        if dummy_docs:
            config = indexer.load_config(assistant_id)
            client = get_qdrant_client(config)
            collection = os.getenv("QDRANT_COLLECTION", "nomic_hybrid")
            add_hybrid_documents(client, collection, dummy_docs, assistant=assistant_id)
            logger.info(f"Successfully indexed {len(dummy_docs)} form documents for {assistant_id}")
            
        return {"status": "success", "indexed_count": len(dummy_docs)}
