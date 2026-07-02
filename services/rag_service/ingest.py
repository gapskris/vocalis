from fastapi import APIRouter, UploadFile, File, Form, BackgroundTasks, Request
from typing import Optional
from utils.logger import logger
import os
import tempfile
import indexer
from limiter_config import limiter

router = APIRouter()

@router.post("/ingest_url")
@limiter.limit("10/minute")
async def ingest_url(
    request: Request,
    background_tasks: BackgroundTasks,
    url: str = Form(...), 
    tenant_id: str = Form(...),
    bot_name: Optional[str] = Form(None),
    data_source_id: Optional[int] = Form(None),
    dynamic: bool = Form(False),
    extra_metadata: Optional[str] = Form(None)
):
    """Ingest URL using Background Tasks for non-blocking execution."""
    import re
    try:
        url_pattern = re.compile(
            r'^(?:http|ftp)s?://' # http:// or https://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+(?:[A-Z]{2,6}\.?|[A-Z0-9-]{2,}\.?)|' # domain...
            r'localhost|' # localhost...
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}|' # ...or ipv4
            r'\[?[A-F0-9]*:[A-F0-9:]+\]?)' # ...or ipv6
            r'(?::\d+)?' # optional port
            r'(?:/?|[/?]\S+)$', re.IGNORECASE)
            
        if not url_pattern.match(url):
            from fastapi import HTTPException
            raise HTTPException(status_code=400, detail=f"Invalid URL format: {url}")

        assistant = tenant_id
        from tasks.ingestion import process_url_task
        task = process_url_task.delay(
            url=url,
            tenant_id=assistant,
            bot_name=bot_name,
            dynamic=dynamic,
            extra_metadata=extra_metadata,
            data_source_id=data_source_id
        )
        
        return {
            "status": "success", 
            "message": f"URL {url} queued for extraction.",
            "task_id": task.id
        }
    except Exception as e:
        logger.error(f"[ingest_url] Error: {e}")
        return {"status": "error", "message": str(e)}

@router.post("/delete_datasource")
async def delete_datasource(
    tenant_id: str = Form(...),
    data_source_id: Optional[int] = Form(None),
    source_name: Optional[str] = Form(None)
):
    """Delete vectors belonging to a specific data source."""
    try:
        config = indexer.load_config(tenant_id)
        collection = os.getenv("QDRANT_COLLECTION", "nomic_hybrid")
        client = indexer.get_qdrant_client(config)
        
        indexer.delete_points_by_datasource(
            client, 
            collection, 
            data_source_id=data_source_id, 
            source_name=source_name
        )
        from core.cache import invalidate_cache
        invalidate_cache(tenant_id)
        
        return {"status": "success", "message": f"Deleted vectors for DS {data_source_id or source_name}"}
    except Exception as e:
        logger.error(f"[delete_datasource] Error: {e}")
        return {"status": "error", "message": str(e)}

@router.post("/ingest_file")
async def ingest_file(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...), 
    tenant_id: str = Form(...),
    bot_name: Optional[str] = Form(None),
    data_source_id: Optional[int] = Form(None),
    extra_metadata: Optional[str] = Form(None)
):
    """Ingest file with streaming upload."""
    try:
        suffix = os.path.splitext(file.filename)[-1].lower()
        fd, tmp_path = tempfile.mkstemp(suffix=suffix)
        
        try:
            with os.fdopen(fd, 'wb') as tmp:
                while True:
                    chunk = await file.read(1024 * 1024)
                    if not chunk:
                        break
                    tmp.write(chunk)
        except Exception as e:
            if 'fd' in locals(): os.close(fd)
            if 'tmp_path' in locals(): os.unlink(tmp_path)
            raise e
        
        from tasks.ingestion import process_document_task
        task = process_document_task.delay(
            file_path=tmp_path,
            tenant_id=tenant_id,
            bot_name=bot_name,
            extra_metadata=extra_metadata,
            data_source_id=data_source_id
        )
        
        return {"status": "success", "task_id": task.id}
    except Exception as e:
        if 'tmp_path' in locals() and os.path.exists(tmp_path):
            os.unlink(tmp_path)
        logger.error(f"[ingest_file] Error: {e}")
        return {"status": "error", "message": str(e)}

@router.post("/ingest_products")
async def ingest_products(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    tenant_id: str = Form(...),
    bot_name: Optional[str] = Form(None),
    data_source_id: Optional[int] = Form(None)
):
    """Ingest structured product data (CSV/JSON) for e-commerce discovery."""
    try:
        suffix = os.path.splitext(file.filename)[-1].lower()
        if suffix not in ['.csv', '.json']:
            from fastapi import HTTPException
            raise HTTPException(status_code=400, detail="Only CSV and JSON files are supported for products.")
            
        fd, tmp_path = tempfile.mkstemp(suffix=suffix)
        
        try:
            with os.fdopen(fd, 'wb') as tmp:
                while True:
                    chunk = await file.read(1024 * 1024)
                    if not chunk:
                        break
                    tmp.write(chunk)
        except Exception as e:
            if 'fd' in locals(): os.close(fd)
            if 'tmp_path' in locals(): os.unlink(tmp_path)
            raise e
        
        from tasks.products import process_products_task
        task = process_products_task.delay(
            file_path=tmp_path,
            tenant_id=tenant_id,
            bot_name=bot_name,
            data_source_id=data_source_id
        )
        
        return {"status": "success", "task_id": task.id}
    except Exception as e:
        if 'tmp_path' in locals() and os.path.exists(tmp_path):
            os.unlink(tmp_path)
        logger.error(f"[ingest_products] Error: {e}")
        return {"status": "error", "message": str(e)}

@router.delete("/delete_document")
async def delete_document(tenant_id: str, source_name: str):
    """Delete all vectors for a specific document with mandatory tenant isolation."""
    try:
        from core.vector_store import get_qdrant_client
        client = get_qdrant_client({}) 
        
        # Shift: Ensure isolation by enforcing tenant-defined collection
        collection_name = os.getenv("QDRANT_COLLECTION", "nomic_hybrid")
        
        from qdrant_client.models import Filter, FieldCondition, MatchValue
        client.delete(
            collection_name=collection_name,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="metadata.source",
                        match=MatchValue(value=source_name)
                    ),
                    FieldCondition(
                        key="assistant",
                        match=MatchValue(value=tenant_id) # Mandatory isolation
                    )
                ]
            )
        )
        return {"status": "success"}
    except Exception as e:
        logger.error(f"[delete_document] Error: {e}")
        return {"status": "error", "message": str(e)}

@router.delete("/delete_bot_data")
async def delete_bot_data(tenant_id: str):
    """Verifiable Erasure for a tenant."""
    try:
        from core.vector_store import get_qdrant_client
        client = get_qdrant_client({})
        from qdrant_client.models import Filter, FieldCondition, MatchValue
        
        col = os.getenv("QDRANT_COLLECTION", "nomic_hybrid")
        for key in ["assistant", "metadata.assistant"]:
            client.delete(
                collection_name=col,
                points_selector=Filter(
                    must=[FieldCondition(key=key, match=MatchValue(value=tenant_id))]
                )
            )
        
        collections = [c.name for c in client.get_collections().collections]
        if tenant_id in collections:
            client.delete_collection(tenant_id)

        return {"status": "success"}
    except Exception as e:
        logger.error(f"[delete_bot_data] Error: {e}")
        return {"status": "error", "message": str(e)}

@router.post("/sync/website")
async def sync_website(request: Request, background_tasks: BackgroundTasks, url: str = Form(...), tenant_id: str = Form(...), depth: int = Form(1), max_pages: int = Form(50), connector_id: Optional[int] = Form(None)):
    from core.connectors.website import WebsiteConnector
    connector = WebsiteConnector()
    config = {"url": url, "assistant_id": tenant_id, "depth": depth, "max_pages": max_pages, "connector_id": connector_id}
    background_tasks.add_task(process_sync_website_background, connector, config)
    return {"status": "success"}

@router.post("/sync/drive")
async def sync_drive(
    request: Request, 
    background_tasks: BackgroundTasks, 
    tenant_id: str = Form(...), 
    folder_id: str = Form(...), 
    credentials_json: Optional[str] = Form(None),
    connector_id: Optional[int] = Form(None)
):
    from core.connectors.drive import GoogleDriveConnector
    connector = GoogleDriveConnector()
    config = {
        "folder_id": folder_id, 
        "assistant_id": tenant_id, 
        "credentials_json": credentials_json,
        "connector_id": connector_id
    }
    background_tasks.add_task(process_sync_drive_background, connector, config)
    return {"status": "success"}

@router.post("/sync/notion")
async def sync_notion(
    request: Request, 
    background_tasks: BackgroundTasks, 
    tenant_id: str = Form(...), 
    notion_api_key: str = Form(...),
    page_id: Optional[str] = Form(None),
    database_id: Optional[str] = Form(None),
    connector_id: Optional[int] = Form(None)
):
    from core.connectors.notion import NotionConnector
    connector = NotionConnector()
    config = {
        "notion_api_key": notion_api_key, 
        "page_id": page_id, 
        "database_id": database_id,
        "assistant_id": tenant_id, 
        "connector_id": connector_id
    }
    background_tasks.add_task(process_sync_generic_background, connector, config, "Notion")
    return {"status": "success"}

@router.post("/sync/jira")
async def sync_jira(
    request: Request, 
    background_tasks: BackgroundTasks, 
    tenant_id: str = Form(...), 
    jira_domain: str = Form(...),
    jira_email: str = Form(...),
    jira_api_token: str = Form(...),
    project_key: str = Form(...),
    connector_id: Optional[int] = Form(None)
):
    from core.connectors.jira import JiraConnector
    connector = JiraConnector()
    config = {
        "jira_domain": jira_domain,
        "jira_email": jira_email,
        "jira_api_token": jira_api_token,
        "project_key": project_key,
        "assistant_id": tenant_id,
        "connector_id": connector_id
    }
    background_tasks.add_task(process_sync_generic_background, connector, config, "Jira")
    return {"status": "success"}

@router.post("/sync/salesforce")
async def sync_salesforce(
    request: Request, 
    background_tasks: BackgroundTasks, 
    tenant_id: str = Form(...), 
    instance_url: str = Form(...),
    access_token: str = Form(...),
    object_type: str = Form("Case"),
    connector_id: Optional[int] = Form(None)
):
    from core.connectors.salesforce import SalesforceConnector
    connector = SalesforceConnector()
    config = {
        "instance_url": instance_url,
        "access_token": access_token,
        "object_type": object_type,
        "assistant_id": tenant_id,
        "connector_id": connector_id
    }
    background_tasks.add_task(process_sync_generic_background, connector, config, "Salesforce")
    return {"status": "success"}

@router.post("/sync/slack")
async def sync_slack(
    request: Request, 
    background_tasks: BackgroundTasks, 
    tenant_id: str = Form(...), 
    slack_token: str = Form(...),
    connector_id: Optional[int] = Form(None)
):
    from core.connectors.slack import SlackConnector
    connector = SlackConnector()
    config = {
        "slack_token": slack_token,
        "assistant_id": tenant_id,
        "connector_id": connector_id
    }
    background_tasks.add_task(process_sync_generic_background, connector, config, "Slack")
    return {"status": "success"}

@router.post("/sync/teams")
async def sync_teams(
    request: Request, 
    background_tasks: BackgroundTasks, 
    tenant_id: str = Form(...), 
    tenant_id_ms: str = Form(...),
    client_id: str = Form(...),
    client_secret: str = Form(...),
    connector_id: Optional[int] = Form(None)
):
    # Teams placeholder
    return {"status": "success", "message": "Teams sync queued (placeholder)"}

@router.post("/sync/whatsapp")
async def sync_whatsapp(
    request: Request, 
    background_tasks: BackgroundTasks, 
    tenant_id: str = Form(...), 
    whatsapp_token: str = Form(...),
    phone_number_id: str = Form(...),
    connector_id: Optional[int] = Form(None)
):
    from core.connectors.whatsapp import WhatsAppConnector
    connector = WhatsAppConnector()
    config = {
        "whatsapp_token": whatsapp_token,
        "phone_number_id": phone_number_id,
        "assistant_id": tenant_id,
        "connector_id": connector_id
    }
    background_tasks.add_task(process_sync_generic_background, connector, config, "WhatsApp")
    return {"status": "success"}

@router.post("/sync/hubspot")
async def sync_hubspot(
    request: Request, 
    background_tasks: BackgroundTasks, 
    tenant_id: str = Form(...), 
    hubspot_token: str = Form(...),
    connector_id: Optional[int] = Form(None)
):
    from core.connectors.hubspot import HubSpotConnector
    connector = HubSpotConnector()
    config = {
        "hubspot_token": hubspot_token,
        "assistant_id": tenant_id,
        "connector_id": connector_id
    }
    background_tasks.add_task(process_sync_generic_background, connector, config, "HubSpot")
    return {"status": "success"}

@router.post("/sync/support")
async def sync_support(
    request: Request, 
    background_tasks: BackgroundTasks, 
    tenant_id: str = Form(...), 
    platform: str = Form(...),
    subdomain: str = Form(...),
    api_token: str = Form(...),
    connector_id: Optional[int] = Form(None)
):
    from core.connectors.support import SupportConnector
    connector = SupportConnector()
    config = {
        "platform": platform,
        "subdomain": subdomain,
        "api_token": api_token,
        "assistant_id": tenant_id,
        "connector_id": connector_id
    }
    background_tasks.add_task(process_sync_generic_background, connector, config, platform.capitalize())
    return {"status": "success"}

@router.post("/sync/email")
async def sync_email(
    request: Request,
    background_tasks: BackgroundTasks,
    tenant_id: str = Form(...),
    platform: str = Form(...),
    filters: str = Form(...),
    credentials_json: Optional[str] = Form(None),
    refresh_token: Optional[str] = Form(None),
    connector_id: Optional[int] = Form(None)
):
    from core.connectors.email import EmailConnector
    connector = EmailConnector()
    config = {
        "platform": platform,
        "filters": filters,
        "credentials_json": credentials_json,
        "refresh_token": refresh_token,
        "assistant_id": tenant_id,
        "connector_id": connector_id
    }
    background_tasks.add_task(process_sync_generic_background, connector, config, platform.capitalize())
    return {"status": "success"}

@router.post("/sync/discord")
async def sync_discord(
    request: Request,
    background_tasks: BackgroundTasks,
    tenant_id: str = Form(...),
    discord_token: str = Form(...),
    channels: str = Form(...),
    connector_id: Optional[int] = Form(None)
):
    from core.connectors.discord import DiscordConnector
    connector = DiscordConnector()
    config = {
        "discord_token": discord_token,
        "channels": channels,
        "assistant_id": tenant_id,
        "connector_id": connector_id
    }
    background_tasks.add_task(process_sync_generic_background, connector, config, "Discord")
    return {"status": "success"}

@router.post("/sync/tabular")
async def sync_tabular(
    request: Request,
    background_tasks: BackgroundTasks,
    tenant_id: str = Form(...),
    platform: str = Form(...),
    source_id: str = Form(...),
    api_token: Optional[str] = Form(None),
    credentials_json: Optional[str] = Form(None),
    refresh_token: Optional[str] = Form(None),
    table_name: Optional[str] = Form(None),
    connector_id: Optional[int] = Form(None)
):
    from core.connectors.tabular import TabularConnector
    connector = TabularConnector()
    config = {
        "platform": platform,
        "source_id": source_id,
        "api_token": api_token,
        "credentials_json": credentials_json,
        "refresh_token": refresh_token,
        "table_name": table_name,
        "assistant_id": tenant_id,
        "connector_id": connector_id
    }
    background_tasks.add_task(process_sync_generic_background, connector, config, platform.capitalize())
    return {"status": "success"}

@router.post("/sync/docs")
async def sync_docs(
    request: Request,
    background_tasks: BackgroundTasks,
    tenant_id: str = Form(...),
    platform: str = Form(...),
    domain: Optional[str] = Form(None),
    email: Optional[str] = Form(None),
    api_token: Optional[str] = Form(None),
    source_id: Optional[str] = Form(None),
    connector_id: Optional[int] = Form(None)
):
    from core.connectors.docs import DocsConnector
    connector = DocsConnector()
    config = {
        "platform": platform,
        "domain": domain,
        "email": email,
        "api_token": api_token,
        "source_id": source_id,
        "assistant_id": tenant_id,
        "connector_id": connector_id
    }
    background_tasks.add_task(process_sync_generic_background, connector, config, platform.capitalize())
    return {"status": "success"}

@router.post("/sync/forms")
async def sync_forms(
    request: Request,
    background_tasks: BackgroundTasks,
    tenant_id: str = Form(...),
    platform: str = Form(...),
    form_id: str = Form(...),
    api_token: Optional[str] = Form(None),
    connector_id: Optional[int] = Form(None)
):
    from core.connectors.forms import FormsConnector
    connector = FormsConnector()
    config = {
        "platform": platform,
        "form_id": form_id,
        "api_token": api_token,
        "assistant_id": tenant_id,
        "connector_id": connector_id
    }
    background_tasks.add_task(process_sync_generic_background, connector, config, platform.capitalize())
    return {"status": "success"}

async def process_sync_website_background(connector, config: dict):
    try:
        await connector.sync(config)
        if config.get("connector_id"):
            from core.db import update_connector_status
            update_connector_status(config["connector_id"], "success")
    except Exception as e:
        logger.error(f"Website sync failed: {e}")
        if config.get("connector_id"):
            from core.db import update_connector_status
            update_connector_status(config["connector_id"], "failed", str(e))

async def process_sync_drive_background(connector, config: dict):
    try:
        await connector.sync(config)
        if config.get("connector_id"):
            from core.db import update_connector_status
            update_connector_status(config["connector_id"], "success")
    except Exception as e:
        logger.error(f"Drive sync failed: {e}")
        if config.get("connector_id"):
            from core.db import update_connector_status
            update_connector_status(config["connector_id"], "failed", str(e))

async def process_sync_generic_background(connector, config: dict, name: str):
    try:
        logger.info(f"Starting {name} sync background task...")
        await connector.sync(config)
        if config.get("connector_id"):
            from core.db import update_connector_status
            update_connector_status(config["connector_id"], "success")
    except Exception as e:
        logger.error(f"{name} sync failed: {e}")
        if config.get("connector_id"):
            from core.db import update_connector_status
            update_connector_status(config["connector_id"], "failed", str(e))
