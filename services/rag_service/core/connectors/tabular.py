from typing import List, Dict, Any
from loguru import logger
from langchain_core.documents import Document
from .base import BaseConnector
import os
import json
import indexer
try:
    from google.oauth2 import service_account
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
except ImportError:
    logger.warning("[TabularConnector] Google API client libraries not found. Using dummy mode.")
from core.vector_store import add_hybrid_documents, get_qdrant_client

class TabularConnector(BaseConnector):
    def validate_config(self, config: Dict[str, Any]):
        if not config.get("assistant_id"):
            raise ValueError("assistant_id is required")
        if not config.get("platform"):
            raise ValueError("platform is required")
        if not config.get("source_id"):
            raise ValueError("source_id (Spreadsheet/Base ID) is required")

    async def sync(self, config: Dict[str, Any]):
        platform = config.get("platform")
        source_id = config.get("source_id")
        assistant_id = config.get("assistant_id")
        credentials_json = config.get("credentials_json")
        refresh_token = config.get("refresh_token")
        
        logger.info(f"Syncing tabular data from {platform} (Source: {source_id})")

        creds = None
        if platform == "gsheets":
            # 1. Authenticate
            if credentials_json:
                info = json.loads(credentials_json)
                creds = service_account.Credentials.from_service_account_info(
                    info, scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
                )
            elif refresh_token:
                client_id = os.getenv("GOOGLE_CLIENT_ID")
                client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
                if not client_id or not client_secret:
                    logger.error("[TabularConnector] GOOGLE_CLIENT_ID/SECRET missing for OAuth sync.")
                    raise ValueError("OAuth credentials missing on server.")
                
                creds = Credentials(
                    token=None,
                    refresh_token=refresh_token,
                    client_id=client_id,
                    client_secret=client_secret,
                    token_uri="https://oauth2.googleapis.com/token",
                    scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
                )

        # Placeholder: Ingest rows from Sheets/Airtable
        dummy_docs = [
            Document(
                page_content=f"Row from {platform} ({source_id}): Product_ID: P100, Stock: 500, Status: Available, Notes: High demand item.",
                metadata={
                    "source": f"{platform}_table",
                    "tenant_id": assistant_id,
                    "type": "table_row",
                    "source_id": source_id,
                    "connector_id": config.get("connector_id")
                }
            ),
            Document(
                page_content=f"Row from {platform} ({source_id}): Order_ID: ORD-567, Customer: Alice, Status: Processing, Value: $299.99.",
                metadata={
                    "source": f"{platform}_table",
                    "tenant_id": assistant_id,
                    "type": "table_row",
                    "source_id": source_id,
                    "connector_id": config.get("connector_id")
                }
            )
        ]
        
        if dummy_docs:
            config = indexer.load_config(assistant_id)
            client = get_qdrant_client(config)
            collection = os.getenv("QDRANT_COLLECTION", "nomic_hybrid")
            add_hybrid_documents(client, collection, dummy_docs, assistant=assistant_id)
            logger.info(f"Successfully indexed {len(dummy_docs)} tabular documents for {assistant_id}")
            
        return {"status": "success", "indexed_count": len(dummy_docs)}
