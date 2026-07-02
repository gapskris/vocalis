import os
import httpx
import base64
from typing import Dict, Any, List
from loguru import logger
from .base import BaseConnector
from ..vector_store import add_hybrid_documents, get_qdrant_client
from ..config import load_config
from langchain_core.documents import Document

class JiraConnector(BaseConnector):
    """
    Syncs issues (tickets) from Jira projects.
    """

    def validate_config(self, source_config: Dict[str, Any]) -> bool:
        required = ["jira_domain", "jira_email", "jira_api_token", "project_key"]
        return all(k in source_config for k in required)

    async def sync(self, source_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Syncs Jira issues into the vector store.
        """
        domain = source_config["jira_domain"]
        email = source_config["jira_email"]
        token = source_config["jira_api_token"]
        project = source_config["project_key"]
        assistant_id = source_config["assistant_id"]
        
        # Prepare Auth Header
        auth_str = f"{email}:{token}"
        encoded_auth = base64.b64encode(auth_str.encode()).decode()
        headers = {
            "Authorization": f"Basic {encoded_auth}",
            "Accept": "application/json"
        }

        stats = {"added": 0, "errors": 0, "skipped": 0}

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                # JQL: project = "PROJ" AND statusCategory != Done (optional)
                # For start, sync all issues in project
                jql = f"project = '{project}'"
                url = f"https://{domain}.atlassian.net/rest/api/3/search"
                
                logger.info(f"[JiraConnector] Searching issues in {project}...")
                
                resp = await client.get(url, headers=headers, params={"jql": jql, "maxResults": 100})
                resp.raise_for_status()
                data = resp.json()
                issues = data.get("issues", [])
                
                for issue in issues:
                    key = issue["key"]
                    fields = issue.get("fields", {})
                    summary = fields.get("summary", "")
                    description_raw = fields.get("description", {})
                    
                    # Jira ADF (Atlassian Document Format) to simple text
                    description_text = self._parse_adf(description_raw)
                    
                    text_content = f"Issue: {key}\nSummary: {summary}\n\n{description_text}"
                    
                    # Ingest
                    if text_content.strip():
                        doc = Document(
                            page_content=text_content,
                            metadata={
                                "source": f"jira://{key}",
                                "source_name": f"{key}: {summary}",
                                "assistant": assistant_id,
                                "project": project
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
                logger.error(f"[JiraConnector] Fatal error during sync: {e}")
                raise e

        logger.info(f"[JiraConnector] Sync complete. Stats: {stats}")
        return stats

    def _parse_adf(self, adf) -> str:
        """Simple recursive ADF to text parser."""
        if not adf or not isinstance(adf, dict): return ""
        text = ""
        content = adf.get("content", [])
        for node in content:
            if node.get("type") == "text":
                text += node.get("text", "")
            elif "content" in node:
                text += self._parse_adf(node)
            if node.get("type") in ["paragraph", "heading"]:
                text += "\n"
        return text
