import os
import httpx
from typing import Dict, Any, List
from loguru import logger
from .base import BaseConnector
from ..vector_store import add_hybrid_documents, get_qdrant_client
from ..config import load_config
from langchain_core.documents import Document

class NotionConnector(BaseConnector):
    """
    Syncs documents from Notion Pages or Databases.
    """

    def validate_config(self, source_config: Dict[str, Any]) -> bool:
        return "notion_api_key" in source_config and ("page_id" in source_config or "database_id" in source_config)

    async def sync(self, source_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Syncs content from Notion.
        """
        notion_api_key = source_config["notion_api_key"]
        assistant_id = source_config["assistant_id"]
        page_id = source_config.get("page_id")
        database_id = source_config.get("database_id")
        
        stats = {"added": 0, "errors": 0, "skipped": 0}
        headers = {
            "Authorization": f"Bearer {notion_api_key}",
            "Notion-Version": "2022-06-28",
            "Content-Type": "application/json"
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                if database_id:
                    # Sync from Database
                    logger.info(f"[NotionConnector] Scanning Database {database_id}...")
                    pages = await self._list_database_pages(client, headers, database_id)
                    for p_id in pages:
                        await self._process_page(client, headers, p_id, assistant_id, stats)
                elif page_id:
                    # Sync single Page
                    logger.info(f"[NotionConnector] Syncing Page {page_id}...")
                    await self._process_page(client, headers, page_id, assistant_id, stats)
                
            except Exception as e:
                logger.error(f"[NotionConnector] Fatal error during sync: {e}")
                raise e

        logger.info(f"[NotionConnector] Sync complete. Stats: {stats}")
        return stats

    async def _list_database_pages(self, client, headers, database_id) -> List[str]:
        url = f"https://api.notion.com/v1/databases/{database_id}/query"
        resp = await client.post(url, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        return [page["id"] for page in data.get("results", [])]

    async def _process_page(self, client, headers, page_id, assistant_id, stats):
        try:
            # 1. Get Page Title
            page_url = f"https://api.notion.com/v1/pages/{page_id}"
            p_resp = await client.get(page_url, headers=headers)
            p_resp.raise_for_status()
            page_data = p_resp.json()
            # Title extraction logic varies by database/page type
            title = "Untitled Notion Page"
            properties = page_data.get("properties", {})
            for prop in properties.values():
                if prop["type"] == "title":
                    title = "".join([t["plain_text"] for t in prop["title"]])
                    break

            # 2. Extract Blocks
            blocks_url = f"https://api.notion.com/v1/blocks/{page_id}/children"
            b_resp = await client.get(blocks_url, headers=headers)
            b_resp.raise_for_status()
            blocks = b_resp.json().get("results", [])
            
            text_content = f"# {title}\n\n"
            for block in blocks:
                type = block["type"]
                if type in ["paragraph", "heading_1", "heading_2", "heading_3", "bulleted_list_item", "numbered_list_item"]:
                    content = block[type].get("rich_text", [])
                    text = "".join([t["plain_text"] for t in content])
                    if text:
                        prefix = "## " if "heading" in type else ""
                        text_content += f"{prefix}{text}\n\n"

            # 3. Create Document & Ingest
            if text_content.strip():
                doc = Document(
                    page_content=text_content,
                    metadata={
                        "source": f"notion://{page_id}",
                        "source_name": title,
                        "assistant": assistant_id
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
            logger.error(f"[NotionConnector] Error processing page {page_id}: {e}")
            stats["errors"] += 1
