from core.config import settings
from typing import Optional, Dict, Any
from pydantic import BaseModel
from .base import BaseServiceClient

# --- Client ---

class RAGServiceClient(BaseServiceClient):
    def __init__(self):
        super().__init__(settings.RAG_SERVICE_URL, settings.RAG_API_KEY, "RAGService")

    async def query(self, assistant: str, query: str, bot_name: Optional[str] = None, top_k: Optional[int] = None, tenant_id: Optional[int] = None, user_metadata: Optional[dict] = None, trace_id: Optional[str] = None) -> Dict[str, Any]:
        """Query RAG service with optional ABAC filters."""
        import json
        # RAG Service expects Form data for /query
        payload = {
            "assistant": assistant,
            "query": query,
            "bot_name": bot_name,
            "top_k": top_k,
            "tenant_id": tenant_id,
            "user_metadata": json.dumps(user_metadata) if user_metadata else None
        }
        # Filter out None values
        payload = {k: v for k, v in payload.items() if v is not None}
        headers = {"X-Trace-ID": trace_id} if trace_id else None
        return await self.post("/query", data=payload, headers=headers)

    async def clear_cache(self, assistant: Optional[str] = None) -> Dict[str, Any]:
        """Clear RAG cache for a specific assistant or all."""
        params = {"assistant": assistant} if assistant else {}
        return await self.post("/api/cache/clear", params=params)

    async def ingest_url(self, url: str, tenant_id: str, bot_name: Optional[str] = None, data_source_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {
            "url": url,
            "tenant_id": tenant_id,
            "bot_name": bot_name,
            "data_source_id": data_source_id
        }
        payload = {k: v for k, v in payload.items() if v is not None}
        return await self.post("/ingest_url", data=payload)

    async def ingest_file(self, file_content: bytes, filename: str, content_type: str, tenant_id: str, bot_name: Optional[str] = None, data_source_id: Optional[int] = None, extra_metadata: Optional[str] = None) -> Dict[str, Any]:
        import io
        data = {
            "tenant_id": tenant_id,
            "bot_name": bot_name,
            "data_source_id": data_source_id,
            "extra_metadata": extra_metadata
        }
        data = {k: v for k, v in data.items() if v is not None}
        files = {
            "file": (filename, io.BytesIO(file_content), content_type)
        }
        return await self.post("/ingest_file", data=data, files=files, timeout=120.0)

    async def sync_drive(self, folder_id: str, tenant_id: str, credentials_json: Optional[str] = None, refresh_token: Optional[str] = None, connector_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {
            "folder_id": folder_id,
            "tenant_id": tenant_id,
            "credentials_json": credentials_json,
            "refresh_token": refresh_token,
            "connector_id": connector_id
        }
        payload = {k: v for k, v in payload.items() if v is not None}
        return await self.post("/sync/drive", data=payload)

    async def sync_notion(self, tenant_id: str, notion_api_key: str, page_id: Optional[str] = None, database_id: Optional[str] = None, connector_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {
            "tenant_id": tenant_id,
            "notion_api_key": notion_api_key,
            "page_id": page_id,
            "database_id": database_id,
            "connector_id": connector_id
        }
        payload = {k: v for k, v in payload.items() if v is not None}
        return await self.post("/sync/notion", data=payload)

    async def sync_jira(self, tenant_id: str, jira_domain: str, jira_email: str, jira_api_token: str, project_key: str, connector_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {
            "tenant_id": tenant_id,
            "jira_domain": jira_domain,
            "jira_email": jira_email,
            "jira_api_token": jira_api_token,
            "project_key": project_key,
            "connector_id": connector_id
        }
        payload = {k: v for k, v in payload.items() if v is not None}
        return await self.post("/sync/jira", data=payload)

    async def sync_salesforce(self, tenant_id: str, instance_url: str, access_token: str, object_type: str = "Case", connector_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {
            "tenant_id": tenant_id,
            "instance_url": instance_url,
            "access_token": access_token,
            "object_type": object_type,
            "connector_id": connector_id
        }
        payload = {k: v for k, v in payload.items() if v is not None}
        return await self.post("/sync/salesforce", data=payload)

    async def sync_slack(self, tenant_id: str, slack_token: str, connector_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {"tenant_id": tenant_id, "slack_token": slack_token, "connector_id": connector_id}
        payload = {k: v for k, v in payload.items() if v is not None}
        return await self.post("/sync/slack", data=payload)

    async def sync_teams(self, tenant_id: str, tenant_id_ms: str, client_id: str, client_secret: str, connector_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {
            "tenant_id": tenant_id, 
            "tenant_id_ms": tenant_id_ms, 
            "client_id": client_id, 
            "client_secret": client_secret, 
            "connector_id": connector_id
        }
        payload = {k: v for k, v in payload.items() if v is not None}
        return await self.post("/sync/teams", data=payload)

    async def sync_whatsapp(self, tenant_id: str, whatsapp_token: str, phone_number_id: str, connector_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {
            "tenant_id": tenant_id, 
            "whatsapp_token": whatsapp_token, 
            "phone_number_id": phone_number_id, 
            "connector_id": connector_id
        }
        payload = {k: v for k, v in payload.items() if v is not None}
        return await self.post("/sync/whatsapp", data=payload)

    async def sync_hubspot(self, tenant_id: str, hubspot_token: str, connector_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {"tenant_id": tenant_id, "hubspot_token": hubspot_token, "connector_id": connector_id}
        payload = {k: v for k, v in payload.items() if v is not None}
        return await self.post("/sync/hubspot", data=payload)

    async def sync_support(self, tenant_id: str, platform: str, subdomain: str, api_token: str, connector_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {
            "tenant_id": tenant_id, 
            "platform": platform, 
            "subdomain": subdomain, 
            "api_token": api_token, 
            "connector_id": connector_id
        }
        payload = {k: v for k, v in payload.items() if v is not None}
        return await self.post("/sync/support", data=payload)

    async def sync_email(self, tenant_id: str, platform: str, labels_or_folders: str, credentials_json: Optional[str] = None, refresh_token: Optional[str] = None, connector_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {
            "tenant_id": tenant_id,
            "platform": platform,
            "filters": labels_or_folders,
            "credentials_json": credentials_json,
            "refresh_token": refresh_token,
            "connector_id": connector_id
        }
        payload = {k: v for k, v in payload.items() if v is not None}
        return await self.post("/sync/email", data=payload)

    async def sync_discord(self, tenant_id: str, discord_token: str, channels: str, connector_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {
            "tenant_id": tenant_id,
            "discord_token": discord_token,
            "channels": channels,
            "connector_id": connector_id
        }
        return await self.post("/sync/discord", data=payload)

    async def sync_tabular(self, tenant_id: str, platform: str, source_id: str, api_token: Optional[str] = None, credentials_json: Optional[str] = None, refresh_token: Optional[str] = None, table_name: Optional[str] = None, connector_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {
            "tenant_id": tenant_id,
            "platform": platform,
            "source_id": source_id,
            "api_token": api_token,
            "credentials_json": credentials_json,
            "refresh_token": refresh_token,
            "table_name": table_name,
            "connector_id": connector_id
        }
        return await self.post("/sync/tabular", data=payload)

    async def sync_docs(self, tenant_id: str, platform: str, domain: Optional[str] = None, email: Optional[str] = None, api_token: Optional[str] = None, source_id: Optional[str] = None, connector_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {
            "tenant_id": tenant_id,
            "platform": platform,
            "domain": domain,
            "email": email,
            "api_token": api_token,
            "source_id": source_id,
            "connector_id": connector_id
        }
        return await self.post("/sync/docs", data=payload)

    async def sync_forms(self, tenant_id: str, platform: str, form_id: str, api_token: Optional[str] = None, connector_id: Optional[int] = None) -> Dict[str, Any]:
        payload = {
            "tenant_id": tenant_id,
            "platform": platform,
            "form_id": form_id,
            "api_token": api_token,
            "connector_id": connector_id
        }
        return await self.post("/sync/forms", data=payload)

    async def delete_datasource(self, tenant_id: str, data_source_id: Optional[int] = None, source_name: Optional[str] = None) -> Dict[str, Any]:
        """Delete vectors for a datasource in RAG service."""
        payload = {
            "tenant_id": tenant_id,
            "data_source_id": data_source_id,
            "source_name": source_name
        }
        payload = {k: v for k, v in payload.items() if v is not None}
        return await self.post("/delete_datasource", data=payload)

# Global Instance
rag_service_client = RAGServiceClient()
