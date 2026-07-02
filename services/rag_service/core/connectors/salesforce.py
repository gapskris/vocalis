import os
import httpx
from typing import Dict, Any, List
from loguru import logger
from .base import BaseConnector
from ..vector_store import add_hybrid_documents, get_qdrant_client
from ..config import load_config
from langchain_core.documents import Document

class SalesforceConnector(BaseConnector):
    """
    Syncs objects (Cases, Knowledge Articles) from Salesforce.
    """

    def validate_config(self, source_config: Dict[str, Any]) -> bool:
        required = ["instance_url", "access_token", "object_type"]
        return all(k in source_config for k in required)

    async def sync(self, source_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Syncs Salesforce objects into the vector store.
        """
        instance_url = source_config["instance_url"].rstrip("/")
        access_token = source_config["access_token"]
        object_type = source_config["object_type"] # e.g. 'Case' or 'Knowledge__kav'
        assistant_id = source_config["assistant_id"]
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }

        stats = {"added": 0, "errors": 0, "skipped": 0}

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                # Query logic
                # We target Subject, Description, and body fields based on object type
                query = f"SELECT Id, Subject, Description FROM {object_type} LIMIT 100"
                if object_type.lower() == 'knowledge__kav':
                    query = "SELECT Id, Title, Summary, Body__c FROM Knowledge__kav WHERE IsLatestVersion = true LIMIT 100"

                url = f"{instance_url}/services/data/v52.0/query"
                
                logger.info(f"[SalesforceConnector] Querying {object_type} from {instance_url}...")
                
                resp = await client.get(url, headers=headers, params={"q": query})
                resp.raise_for_status()
                data = resp.json()
                records = data.get("records", [])
                
                for record in records:
                    rec_id = record["Id"]
                    # Extract text content
                    title = record.get("Subject") or record.get("Title") or "Salesforce Record"
                    body = record.get("Description") or record.get("Summary") or record.get("Body__c") or ""
                    
                    text_content = f"Salesforce {object_type}: {title}\n\n{body}"
                    
                    # Ingest
                    if text_content.strip():
                        doc = Document(
                            page_content=text_content,
                            metadata={
                                "source": f"salesforce://{rec_id}",
                                "source_name": title,
                                "assistant": assistant_id,
                                "object_type": object_type
                            }
                        )
                        
                        # Use consistent indexer logic for chunking
                        import indexer
                        config = load_config(assistant_id)
                        splitter = indexer.get_text_splitter(
                            chunk_size=config.get("chunk_size", 1000), 
                            chunk_overlap=config.get("chunk_overlap", 200)
                        )
                        docs_to_index = splitter.create_documents(
                            [text_content], 
                            metadatas=[doc.metadata]
                        )

                        client_q = get_qdrant_client(config)
                        collection = os.getenv("QDRANT_COLLECTION", "nomic_hybrid")
                        add_hybrid_documents(client_q, collection, docs_to_index, assistant=assistant_id)
                        stats["added"] += len(docs_to_index)
                
            except Exception as e:
                logger.error(f"[SalesforceConnector] Fatal error during sync: {e}")
                raise e

        logger.info(f"[SalesforceConnector] Sync complete. Stats: {stats}")
        return stats
