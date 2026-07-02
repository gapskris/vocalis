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

class HubSpotConnector(BaseConnector):
    """Connector for HubSpot CRM ingestion."""
    
    def validate_config(self, source_config: Dict[str, Any]) -> bool:
        return "hubspot_token" in source_config and "assistant_id" in source_config

    async def sync(self, source_config: Dict[str, Any]) -> Dict[str, Any]:
        token = source_config["hubspot_token"]
        assistant_id = source_config["assistant_id"]
        
        logger.info(f"[HubSpotConnector] Starting sync for tenant: {assistant_id}")
        stats = {"added": 0, "errors": 0}
        
        try:
            splitter = get_text_splitter()
            all_docs = []
            
            # Fetch Deals
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    "https://api.hubapi.com/crm/v3/objects/deals",
                    headers={"Authorization": f"Bearer {token}"},
                    params={"limit": 20, "properties": "dealname,amount,dealstage"}
                )
                if resp.status_code == 200:
                    deals = resp.json().get("results", [])
                    for deal in deals:
                        props = deal.get('properties', {})
                        content = f"HubSpot Deal: {props.get('dealname')} | Amount: {props.get('amount')} | Stage: {props.get('dealstage')}"
                        chunks = splitter.split_text(content)
                        for chunk in chunks:
                            all_docs.append(Document(page_content=chunk, metadata={"source": "hubspot", "type": "deal", "id": deal['id']}))
            
            if all_docs:
                config = load_config(assistant_id)
                client = get_qdrant_client(config)
                collection = os.getenv("QDRANT_COLLECTION", settings.QDRANT_COLLECTION)
                await asyncio.to_thread(add_hybrid_documents, client, collection, all_docs, assistant=assistant_id)
                stats["added"] = len(all_docs)
                
            return stats
            
        except Exception as e:
            logger.error(f"[HubSpotConnector] Error: {e}")
            stats["errors"] = 1
            return stats
