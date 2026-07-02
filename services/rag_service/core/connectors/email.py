import os
import json
import base64
from typing import List, Dict, Any
from loguru import logger
from langchain_core.documents import Document

try:
    from google.oauth2 import service_account
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
except ImportError:
    logger.warning("[EmailConnector] Google API client libraries not found. Using dummy mode.")

import indexer
from .base import BaseConnector
from core.vector_store import add_hybrid_documents, get_qdrant_client

class EmailConnector(BaseConnector):
    def validate_config(self, config: Dict[str, Any]):
        if not config.get("assistant_id"):
            raise ValueError("assistant_id is required")
        if not config.get("platform"):
            raise ValueError("platform is required")

    async def sync(self, config: Dict[str, Any]):
        platform = config.get("platform")
        filters = config.get("filters", "")
        assistant_id = config.get("assistant_id")
        credentials_json = config.get("credentials_json")
        refresh_token = config.get("refresh_token")
        
        if platform.lower() != "gmail":
            logger.warning(f"Platform {platform} not fully supported yet in cloud mode (non-gmail).")
            return {"status": "skipped", "message": f"Platform {platform} not supported"}

        logger.info(f"Syncing emails from Gmail with labels: {filters}")
        
        try:
            # 1. Authenticate
            creds = None
            if credentials_json:
                info = json.loads(credentials_json)
                creds = service_account.Credentials.from_service_account_info(
                    info, scopes=['https://www.googleapis.com/auth/gmail.readonly']
                )
            elif refresh_token:
                client_id = os.getenv("GOOGLE_CLIENT_ID")
                client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
                if not client_id or not client_secret:
                    logger.error("[EmailConnector] GOOGLE_CLIENT_ID/SECRET missing for OAuth sync.")
                    raise ValueError("OAuth credentials missing on server.")
                
                creds = Credentials(
                    token=None,
                    refresh_token=refresh_token,
                    client_id=client_id,
                    client_secret=client_secret,
                    token_uri="https://oauth2.googleapis.com/token",
                    scopes=['https://www.googleapis.com/auth/gmail.readonly']
                )
            else:
                # Fallback to default file if exists
                creds_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "credentials.json")
                if os.path.exists(creds_path):
                    creds = service_account.Credentials.from_service_account_file(
                        creds_path, scopes=['https://www.googleapis.com/auth/gmail.readonly']
                    )
            
            if not creds:
                if os.getenv("ENVIRONMENT") == "production":
                   raise ValueError("No valid Google credentials provided for Gmail sync.")
                
                logger.warning("[EmailConnector] No credentials provided. Falling back to MOCK mode for development.")
                # Mock Mode fallback
                docs = [
                    Document(
                        page_content=f"MOCK Email: Subject: Support Request #123\nFrom: customer@example.com\n\nHi system, I need help with my policy.",
                        metadata={
                            "source": "gmail://mock_123",
                            "tenant_id": assistant_id,
                            "type": "email",
                            "subject": "Support Request #123",
                            "sender": "customer@example.com",
                            "connector_id": config.get("connector_id")
                        }
                    ),
                    Document(
                        page_content=f"MOCK Email: Subject: Feedback Received\nFrom: feedback@internal.com\n\nThe new UI is very snappy!",
                        metadata={
                            "source": "gmail://mock_456",
                            "tenant_id": assistant_id,
                            "type": "email",
                            "subject": "Feedback Received",
                            "sender": "feedback@internal.com",
                            "connector_id": config.get("connector_id")
                        }
                    )
                ]
            else:
                service = build('gmail', 'v1', credentials=creds)
                
                # 2. List Messages
                # We treat 'filters' as labels or search query
                query = f"label:{filters}" if filters and "," not in filters else filters
                
                results = service.users().messages().list(userId='me', q=query, maxResults=50).execute()
                messages = results.get('messages', [])
                
                docs = []
                for msg in messages:
                    msg_id = msg['id']
                    m = service.users().messages().get(userId='me', id=msg_id, format='full').execute()
                    
                    payload = m.get('payload', {})
                    headers = payload.get('headers', [])
                    subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
                    sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown')
                    
                    # Extract text body
                    body = ""
                    if 'parts' in payload:
                        for part in payload['parts']:
                            if part['mimeType'] == 'text/plain':
                                data = part['body'].get('data')
                                if data:
                                    body = base64.urlsafe_b64decode(data).decode('utf-8')
                                    break
                    else:
                        data = payload.get('body', {}).get('data')
                        if data:
                            body = base64.urlsafe_b64decode(data).decode('utf-8')

                    if not body:
                        body = m.get('snippet', '')

                    docs.append(Document(
                        page_content=f"Subject: {subject}\nFrom: {sender}\n\n{body}",
                        metadata={
                            "source": f"gmail://{msg_id}",
                            "tenant_id": assistant_id,
                            "type": "email",
                            "subject": subject,
                            "sender": sender,
                            "connector_id": config.get("connector_id")
                        }
                    ))

            if docs:
                indexer_config = indexer.load_config(assistant_id)
                client = get_qdrant_client(indexer_config)
                collection = os.getenv("QDRANT_COLLECTION", "nomic_hybrid")
                add_hybrid_documents(client, collection, docs, assistant=assistant_id)
                logger.info(f"Successfully indexed {len(docs)} Gmail documents for {assistant_id}")
                return {"status": "success", "indexed_count": len(docs)}
            
            return {"status": "success", "indexed_count": 0}

        except Exception as e:
            logger.error(f"Gmail sync failed: {e}")
            raise e
