from abc import ABC, abstractmethod
from typing import Type, Dict, Optional
from core.config import settings
import hashlib
import json
from utils.logger import logger
import httpx
from bs4 import BeautifulSoup
from datetime import datetime
from sqlalchemy.orm import Session
from models import KnowledgeConnector, Bot, DataSource
from database import SessionLocal


class BaseConnector(ABC):
    """Abstract base class for all enterprise knowledge connectors."""
    
    def __init__(self, db: Session, connector: KnowledgeConnector):
        self.db = db
        self.connector = connector
        self.config = connector.source_config or {}

    @abstractmethod
    async def sync(self):
        """Execute the synchronization logic for this connector."""
        pass


class ConnectorRegistry:
    """Registry to manage and retrieve connector implementations dynamically."""
    
    _registry: Dict[str, Type[BaseConnector]] = {}

    @classmethod
    def register(cls, connector_type: str, connector_class: Type[BaseConnector]):
        cls._registry[connector_type] = connector_class
        logger.info(f"Registered connector type: {connector_type}")

    @classmethod
    def get_connector(cls, connector_type: str, db: Session, connector: KnowledgeConnector) -> Optional[BaseConnector]:
        conn_cls = cls._registry.get(connector_type)
        if conn_cls:
            return conn_cls(db, connector)
        return None


class ConnectorManager:
    def __init__(self, db: Session):
        self.db = db

    def get_connector(self, connector_id: int):
        return self.db.query(KnowledgeConnector).filter(KnowledgeConnector.id == connector_id).first()

    def create_connector(self, bot_id: int, connector_type: str, source_config: dict):
        connector = KnowledgeConnector(
            bot_id=bot_id,
            connector_type=connector_type,
            source_config=source_config,
            last_sync_status="pending"
        )
        self.db.add(connector)
        self.db.commit()
        self.db.refresh(connector)
        return connector

    def list_connectors(self, bot_id: int):
        return self.db.query(KnowledgeConnector).filter(KnowledgeConnector.bot_id == bot_id).all()

    async def sync_all_active_connectors(self):
        """
        Trigger a sync job for all registered knowledge connectors.
        Used by the periodic background scheduler.
        """
        connectors = self.db.query(KnowledgeConnector).all()
        logger.info(f"Triggering periodic sync for {len(connectors)} connectors.")
        
        for conn in connectors:
            try:
                await self.run_sync_job(conn.id)
            except Exception as e:
                logger.error(f"Failed periodic sync for connector {conn.id}: {e}")

    async def run_sync_job(self, connector_id: int):
        """
        Main entry point for the background job.
        Uses the ConnectorRegistry to instantiate the appropriate connector logic.
        """
        db = SessionLocal()
        try:
            connector = db.query(KnowledgeConnector).filter(KnowledgeConnector.id == connector_id).first()
            if not connector:
                logger.error(f"Connector {connector_id} not found during sync job.")
                return

            logger.info(f"Starting sync for Connector {connector_id} ({connector.connector_type})")
            
            # Use dynamic registry
            instance = ConnectorRegistry.get_connector(connector.connector_type, db, connector)
            if not instance:
                logger.error(f"No connector implementation found for type: {connector.connector_type}")
                connector.last_sync_status = "failed"
                db.commit()
                return

            await instance.sync()
            
            # Update success status
            connector.last_sync_at = datetime.utcnow()
            connector.last_sync_status = "success"
            db.commit()
            
        except Exception as e:
            logger.error(f"Sync execution failed for {connector_id}: {e}")
            if connector:
                connector.last_sync_status = "failed"
                db.commit()
        finally:
            db.close()


class WebsiteConnector(BaseConnector):
    async def sync(self):
        url = self.config.get('url')
        if not url:
            raise ValueError("No URL provided in source_config")

        content = await self.fetch_content(url)
        if not content:
            logger.warning(f"No content fetched from {url}")
            return

        content_hash = hashlib.md5(content.encode('utf-8')).hexdigest()
        if self.connector.last_content_hash == content_hash:
            logger.info(f"Content unchanged for {url}. Skipping re-index.")
            return

        logger.info(f"Change detected for {url}. Re-indexing.")
        success = await self.trigger_rag_ingestion(url)
        
        if success:
            self.connector.last_content_hash = content_hash
            self.db.commit()
        else:
            raise Exception("Failed to ingest content to RAG Service")

    async def fetch_content(self, url: str) -> str:
        async with httpx.AsyncClient(verify=False, timeout=settings.RAG_SERVICE_TIMEOUT) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, 'html.parser')
            for script in soup(["script", "style"]):
                script.extract()
            text = soup.get_text()
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            return '\n'.join(chunk for chunk in chunks if chunk)

    async def trigger_rag_ingestion(self, url: str):
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        try:
            resp = await rag_service_client.ingest_url(url=url, tenant_id=assistant_id, bot_name=bot.name)
            return resp.get("status") == "success"
        except Exception as e:
            logger.error(f"Error calling RAG service for {url}: {e}")
            return False


class DriveConnector(BaseConnector):
    async def sync(self):
        folder_id = self.config.get('drive_url') or self.config.get('folder_id')
        if not folder_id:
            logger.error(f"No folder_id/drive_url for connector {self.connector.id}")
            return

        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        credentials_json = self.config.get("credentials_json") or self.config.get("gdrive_auth")
        refresh_token = self.config.get("refresh_token")

        try:
            resp = await rag_service_client.sync_drive(
                folder_id=folder_id,
                tenant_id=assistant_id,
                credentials_json=credentials_json,
                refresh_token=refresh_token,
                connector_id=self.connector.id
            )
            if resp.get("status") != "success":
                raise Exception(f"RAG Service Drive sync failed: {resp.get('message')}")
        except Exception as e:
            logger.error(f"Error calling RAG service for Drive sync: {e}")
            raise


class NotionConnector(BaseConnector):
    """Notion integration logic using RAG service."""
    async def sync(self):
        logger.info(f"Triggering Notion sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        
        resp = await rag_service_client.sync_notion(
            tenant_id=assistant_id,
            notion_api_key=self.config.get("notion_api_key"),
            page_id=self.config.get("page_id"),
            database_id=self.config.get("database_id"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Notion sync failed: {resp.get('message')}")


class JiraConnector(BaseConnector):
    """Jira integration logic using RAG service."""
    async def sync(self):
        logger.info(f"Triggering Jira sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        
        resp = await rag_service_client.sync_jira(
            tenant_id=assistant_id,
            jira_domain=self.config.get("jira_domain"),
            jira_email=self.config.get("jira_email"),
            jira_api_token=self.config.get("jira_api_token"),
            project_key=self.config.get("project_key"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Jira sync failed: {resp.get('message')}")

class SalesforceConnector(BaseConnector):
    """Salesforce integration logic using RAG service."""
    async def sync(self):
        logger.info(f"Triggering Salesforce sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        
        resp = await rag_service_client.sync_salesforce(
            tenant_id=assistant_id,
            instance_url=self.config.get("instance_url"),
            access_token=self.config.get("access_token"),
            object_type=self.config.get("object_type", "Case"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Salesforce sync failed: {resp.get('message')}")


class SlackConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering Slack sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        
        resp = await rag_service_client.sync_slack(
            tenant_id=assistant_id,
            slack_token=self.config.get("slack_token"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Slack sync failed: {resp.get('message')}")


class TeamsConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering Teams sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        
        resp = await rag_service_client.sync_teams(
            tenant_id=assistant_id,
            tenant_id_ms=self.config.get("tenant_id"),
            client_id=self.config.get("client_id"),
            client_secret=self.config.get("client_secret"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Teams sync failed: {resp.get('message')}")


class WhatsAppConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering WhatsApp sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        
        resp = await rag_service_client.sync_whatsapp(
            tenant_id=assistant_id,
            whatsapp_token=self.config.get("whatsapp_token"),
            phone_number_id=self.config.get("phone_number_id"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service WhatsApp sync failed: {resp.get('message')}")


class HubSpotConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering HubSpot sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        
        resp = await rag_service_client.sync_hubspot(
            tenant_id=assistant_id,
            hubspot_token=self.config.get("hubspot_token"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service HubSpot sync failed: {resp.get('message')}")


class ZendeskConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering Zendesk sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        
        resp = await rag_service_client.sync_support(
            tenant_id=assistant_id,
            platform="zendesk",
            subdomain=self.config.get("subdomain"),
            api_token=self.config.get("api_token"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Zendesk sync failed: {resp.get('message')}")


class IntercomConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering Intercom sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        
        resp = await rag_service_client.sync_support(
            tenant_id=assistant_id,
            platform="intercom",
            subdomain=self.config.get("subdomain"),
            api_token=self.config.get("api_token"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Intercom sync failed: {resp.get('message')}")


class ZapierConnector(BaseConnector):
    async def sync(self):
        # Zapier is a push-based connector, but we provide a sync() method 
        # that could be used to fetch recent history if Zapier stores it.
        # For now, it's a placeholder.
        logger.info(f"Zapier sync for connector {self.connector.id} (Push-only)")
        pass

class GmailConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering Gmail sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        resp = await rag_service_client.sync_email(
            tenant_id=assistant_id,
            platform="gmail",
            labels_or_folders=self.config.get("gmail_labels", ""),
            credentials_json=self.config.get("credentials_json"),
            refresh_token=self.config.get("refresh_token"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Gmail sync failed: {resp.get('message')}")

class OutlookConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering Outlook sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        resp = await rag_service_client.sync_email(
            tenant_id=assistant_id,
            platform="outlook",
            labels_or_folders=self.config.get("outlook_folders", ""),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Outlook sync failed: {resp.get('message')}")

class DiscordConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering Discord sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        resp = await rag_service_client.sync_discord(
            tenant_id=assistant_id,
            discord_token=self.config.get("discord_token"),
            channels=self.config.get("discord_channels", ""),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Discord sync failed: {resp.get('message')}")

class SheetsConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering Google Sheets sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        resp = await rag_service_client.sync_tabular(
            tenant_id=assistant_id,
            platform="gsheets",
            source_id=self.config.get("spreadsheet_id"),
            credentials_json=self.config.get("credentials_json"),
            refresh_token=self.config.get("refresh_token"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Sheets sync failed: {resp.get('message')}")

class AirtableConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering Airtable sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        resp = await rag_service_client.sync_tabular(
            tenant_id=assistant_id,
            platform="airtable",
            source_id=self.config.get("base_id"),
            api_token=self.config.get("airtable_token"),
            table_name=self.config.get("table_name"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Airtable sync failed: {resp.get('message')}")

class ConfluenceConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering Confluence sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        resp = await rag_service_client.sync_docs(
            tenant_id=assistant_id,
            platform="confluence",
            domain=self.config.get("confluence_domain"),
            email=self.config.get("confluence_email"),
            api_token=self.config.get("confluence_token"),
            source_id=self.config.get("space_key"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Confluence sync failed: {resp.get('message')}")

class TrelloConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering Trello sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        resp = await rag_service_client.sync_docs(
            tenant_id=assistant_id,
            platform="trello",
            api_token=self.config.get("trello_token"),
            source_id=self.config.get("board_id"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Trello sync failed: {resp.get('message')}")

class AsanaConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering Asana sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        resp = await rag_service_client.sync_docs(
            tenant_id=assistant_id,
            platform="asana",
            api_token=self.config.get("asana_token"),
            source_id=self.config.get("project_id"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Asana sync failed: {resp.get('message')}")

class TypeformConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering Typeform sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        resp = await rag_service_client.sync_forms(
            tenant_id=assistant_id,
            platform="typeform",
            form_id=self.config.get("form_id"),
            api_token=self.config.get("typeform_token"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service Typeform sync failed: {resp.get('message')}")

class GFormsConnector(BaseConnector):
    async def sync(self):
        logger.info(f"Triggering GForms sync for connector {self.connector.id}")
        from core.clients.rag_service import rag_service_client
        bot = self.connector.bot
        assistant_id = f"tenant_{bot.tenant_id}_bot{bot.tenant_bot_index}"
        resp = await rag_service_client.sync_forms(
            tenant_id=assistant_id,
            platform="gforms",
            form_id=self.config.get("form_id"),
            connector_id=self.connector.id
        )
        if resp.get("status") != "success":
            raise Exception(f"RAG Service GForms sync failed: {resp.get('message')}")


# ─── Registry Registration ──────────────────────────────────────────────────
ConnectorRegistry.register('website', WebsiteConnector)
ConnectorRegistry.register('drive', DriveConnector)
ConnectorRegistry.register('notion', NotionConnector)
ConnectorRegistry.register('jira', JiraConnector)
ConnectorRegistry.register('salesforce', SalesforceConnector)
ConnectorRegistry.register('slack', SlackConnector)
ConnectorRegistry.register('teams', TeamsConnector)
ConnectorRegistry.register('whatsapp', WhatsAppConnector)
ConnectorRegistry.register('hubspot', HubSpotConnector)
ConnectorRegistry.register('zendesk', ZendeskConnector)
ConnectorRegistry.register('intercom', IntercomConnector)
ConnectorRegistry.register('zapier', ZapierConnector)
ConnectorRegistry.register('gdrive', DriveConnector)
ConnectorRegistry.register('gmail', GmailConnector)
ConnectorRegistry.register('outlook', OutlookConnector)
ConnectorRegistry.register('discord', DiscordConnector)
ConnectorRegistry.register('gsheets', SheetsConnector)
ConnectorRegistry.register('airtable', AirtableConnector)
ConnectorRegistry.register('confluence', ConfluenceConnector)
ConnectorRegistry.register('trello', TrelloConnector)
ConnectorRegistry.register('asana', AsanaConnector)
ConnectorRegistry.register('typeform', TypeformConnector)
ConnectorRegistry.register('gforms', GFormsConnector)
