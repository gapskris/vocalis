import os
import io
import json
from typing import Dict, Any, List
from loguru import logger
from datetime import datetime
from langchain_core.documents import Document

# Google Library Imports
try:
    from google.oauth2 import service_account
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseDownload
except ImportError:
    # We will handle missing deps gracefully or assume they are installed
    logger.warning("[GoogleDriveConnector] Google API client libraries not found. Please install `google-api-python-client google-auth-httplib2 google-auth-oauthlib`")

from .base import BaseConnector
from ..ingestion import text_segments_from_file
from ..vector_store import add_hybrid_documents, get_qdrant_client
from ..config import settings
from ..config import load_config
import tempfile
from pathlib import Path

class GoogleDriveConnector(BaseConnector):
    """
    Syncs documents from a Google Drive Folder.
    """
    
    SCOPES = ['https://www.googleapis.com/auth/drive.readonly']

    def validate_config(self, source_config: Dict[str, Any]) -> bool:
        return "folder_id" in source_config and "assistant_id" in source_config

    async def sync(self, source_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Syncs files from a Google Drive folder.
        
        Config:
            folder_id: ID of the GDrive folder
            assistant_id: Tenant/Bot ID
            credentials_json: Optional JSON string of service account key. 
                              If not provided, looks for GOOGLE_APPLICATION_CREDENTIALS env.
        """
        folder_id = source_config["folder_id"]
        assistant_id = source_config["assistant_id"]
        creds_json = source_config.get("credentials_json")
        refresh_token = source_config.get("refresh_token")
        
        stats = {"added": 0, "errors": 0, "skipped": 0}
        
        try:
            # 1. Authenticate
            creds = None
            if creds_json:
                info = json.loads(creds_json)
                creds = service_account.Credentials.from_service_account_info(info, scopes=self.SCOPES)
            elif refresh_token:
                # Use standard Google Client ID/Secret from env for refresh token exchange
                client_id = os.getenv("GOOGLE_CLIENT_ID")
                client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
                
                if not client_id or not client_secret:
                    logger.error("[DriveConnector] GOOGLE_CLIENT_ID/SECRET missing for OAuth sync.")
                    raise ValueError("OAuth credentials missing on server.")
                
                creds = Credentials(
                    token=None,
                    refresh_token=refresh_token,
                    client_id=client_id,
                    client_secret=client_secret,
                    token_uri="https://oauth2.googleapis.com/token",
                    scopes=self.SCOPES
                )

            if not creds:
                if os.getenv("ENVIRONMENT") == "production":
                   raise ValueError("No valid Google credentials provided for Google Drive sync.")
                
                logger.warning("[DriveConnector] No credentials provided. Falling back to MOCK mode for development.")
                # Mock Mode fallback
                docs = [
                    Document(
                        page_content=f"MOCK GDrive File: Roadmap_2024.pdf\nObjectives: Expand RAG service to support multi-modal inputs and improve latency by 40%.",
                        metadata={
                            "source": f"gdrive://mock_789",
                            "source_name": "Roadmap_2024.pdf",
                            "tenant_id": assistant_id,
                            "type": "document",
                            "gdrive_folder": folder_id,
                            "connector_id": source_config.get("connector_id")
                        }
                    ),
                    Document(
                        page_content=f"MOCK GDrive File: Security_Guidelines.docx\nAll employees must rotate API keys every 90 days and use hardware MFA.",
                        metadata={
                            "source": f"gdrive://mock_012",
                            "source_name": "Security_Guidelines.docx",
                            "tenant_id": assistant_id,
                            "type": "document",
                            "gdrive_folder": folder_id,
                            "connector_id": source_config.get("connector_id")
                        }
                    )
                ]
                
                # Index mock docs
                config_idx = load_config(assistant_id)
                client = get_qdrant_client(config_idx)
                collection = os.getenv("QDRANT_COLLECTION", settings.QDRANT_COLLECTION)
                add_hybrid_documents(client, collection, docs, assistant=assistant_id)
                stats["added"] += len(docs)
                return stats

            service = build('drive', 'v3', credentials=creds)

            # 2. List Files
            # Query: parents in 'folder_id' and not trashed
            # We support: proper PDF, Google Docs (exported to txt), Text files
            query = f"'{folder_id}' in parents and trashed = false"
            
            logger.info(f"[DriveConnector] Scanning folder {folder_id}...")
            
            results = service.files().list(
                q=query, 
                pageSize=100, 
                fields="nextPageToken, files(id, name, mimeType, modifiedTime)"
            ).execute()
            
            items = results.get('files', [])
            
            if not items:
                logger.info("[DriveConnector] No files found.")
                return stats

            for item in items:
                file_id = item['id']
                name = item['name']
                mime = item['mimeType']
                
                # Check if we should process this file
                # TODO: Check 'last_sync' time from DB to calculate 'skipped'. For now, always sync (upsert is idempotent)
                
                logger.info(f"[DriveConnector] Processing {name} ({mime})...")
                
                try:
                    content_bytes = None
                    is_gdoc = False
                    
                    if mime == 'application/vnd.google-apps.document':
                        # Export Google Doc to plain text
                        request = service.files().export_media(fileId=file_id, mimeType='text/plain')
                        is_gdoc = True
                    elif mime in ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'text/plain']:
                        # Download binary
                        request = service.files().get_media(fileId=file_id)
                    else:
                        logger.info(f"[DriveConnector] Skipping unsupported type: {mime}")
                        stats["skipped"] += 1
                        continue

                    # Download to temp file
                    fh = io.BytesIO()
                    downloader = MediaIoBaseDownload(fh, request)
                    done = False
                    while done is False:
                        status, done = downloader.next_chunk()
                    
                    # Create temp file on disk because `text_segments_from_file` expects a Path
                    suffix = ".txt" if is_gdoc else os.path.splitext(name)[1]
                    if not suffix and mime == 'text/plain': suffix = ".txt"
                    
                    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                        tmp.write(fh.getvalue())
                        tmp_path = tmp.name
                    
                    # Ingest
                    # We pass a config mock
                    config = {"chunk_size": 1000, "chunk_overlap": 200}
                    docs = text_segments_from_file(Path(tmp_path), 1000, 200, config)
                    
                    # Clean up temp
                    os.unlink(tmp_path)
                    
                    if docs:
                        # Add Metadata
                        for d in docs:
                            d.metadata["source"] = f"gdrive://{file_id}"
                            d.metadata["source_name"] = name
                            d.metadata["gdrive_folder"] = folder_id

                        # Index
                        config = load_config(assistant_id)
                        client = get_qdrant_client(config)
                        collection = os.getenv("QDRANT_COLLECTION", settings.QDRANT_COLLECTION)
                        add_hybrid_documents(client, collection, docs, assistant=assistant_id)
                        stats["added"] += len(docs)
                    else:
                        logger.warning(f"[DriveConnector] No text extracted from {name}")
                        
                except Exception as e:
                    logger.error(f"[DriveConnector] Error processing {name}: {e}")
                    stats["errors"] += 1

        except Exception as e:
            logger.error(f"[DriveConnector] Fatal error: {e}")
            raise e
            
        logger.info(f"[DriveConnector] Sync complete. Stats: {stats}")
        return stats
