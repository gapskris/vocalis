"""
Connectors Router
Handles: KnowledgeConnectors CRUD, website crawl sync, Google Drive sync,
         file upload ingestion, data-source management.
"""
import io
from typing import Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session

from database import get_db
from models import Bot, DataSource, KnowledgeConnector
from core.security import get_current_key_or_user
from connectors import ConnectorManager
from utils.logger import logger
from core.clients.rag_service import rag_service_client
from google_auth_oauthlib.flow import Flow
import os
import json

router = APIRouter(prefix="/api", tags=["Connectors & Data Sources"])




# ─── Schemas ─────────────────────────────────────────────────────────────────

class ConnectorCreate(BaseModel):
    bot_id: int
    connector_type: str  # 'website' | 'drive'
    source_config: dict


class SyncWebsiteRequest(BaseModel):
    bot_id: int
    url: str


class SyncDriveRequest(BaseModel):
    bot_id: int
    drive_url: str


# ─── File Upload ──────────────────────────────────────────────────────────────

@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    bot_id: int = Form(...),
    file: UploadFile = File(None),
    url: Optional[str] = Form(None),
    deidentify_pixels: bool = Form(True),
    current_user: dict = Depends(get_current_key_or_user),
    db: Session = Depends(get_db),
):
    """
    Ingest a document (file or URL) into the RAG knowledge base for a bot.
    Accepts multipart/form-data with either a file or a URL (or both).
    """
    tenant_id = current_user.get("tenant_id")

    # Verify the bot belongs to this tenant
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == tenant_id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")

    assistant_id = f"tenant_{tenant_id}_bot{bot.tenant_bot_index}"
    results = []

    # ── File upload path ────────────────────────────────────────────────────
    if file and file.filename:
        content = await file.read()
        ds = DataSource(
            bot_id=bot_id,
            tenant_id=tenant_id,
            source_type="file",
            source_name=file.filename,
            status="pending",
        )
        db.add(ds); db.commit(); db.refresh(ds)

        try:
            extra_meta = {"deidentify_pixels": deidentify_pixels}
            # Shift: Use centralized rag_service_client.ingest_file for standardized multipart upload
            resp = await rag_service_client.ingest_file(
                file_content=content,
                filename=file.filename,
                content_type=file.content_type or "application/octet-stream",
                tenant_id=assistant_id,
                bot_name=bot.name,
                data_source_id=ds.id,
                extra_metadata=json.dumps(extra_meta)
            )
            task_id = resp.get("task_id")
            ds.task_id = task_id
            results.append({"file": file.filename, "status": "processing", "task_id": task_id})
        except Exception as e:
            ds.status = "failed"
            ds.error_message = str(e)[:500]
            results.append({"file": file.filename, "status": "failed", "error": str(e)})
        finally:
            db.commit()

    # ── URL ingestion path ───────────────────────────────────────────────────
    if url:
        ds = DataSource(
            bot_id=bot_id,
            tenant_id=tenant_id,
            source_type="url",
            source_name=url,
            status="pending",
        )
        db.add(ds); db.commit(); db.refresh(ds)

        try:
            # Shift: Use centralized rag_service_client.ingest_url strategy
            resp = await rag_service_client.ingest_url(
                url=url,
                tenant_id=assistant_id,
                bot_name=bot.name,
                data_source_id=ds.id
            )
            if resp.get("status") == "success":
                task_id = resp.get("task_id")
                ds.task_id = task_id
                results.append({"url": url, "status": "processing", "task_id": task_id})
            else:
                ds.status = "failed"
                ds.error_message = resp.get("message", "Unknown error from RAG service")
                results.append({"url": url, "status": "failed", "error": ds.error_message})
        except Exception as e:
            ds.status = "failed"
            ds.error_message = str(e)[:500]
            results.append({"url": url, "status": "failed", "error": str(e)})
        finally:
            db.commit()

    if not results:
        raise HTTPException(status_code=400, detail="No file or URL provided")

    # Invalidate cache if any successful ingestion
    if any(r.get("status") == "ingested" for r in results):
        await rag_service_client.clear_cache(assistant_id)

    return {"status": "success", "results": results}


# ─── Connectors (Website / Google Drive) ─────────────────────────────────────

@router.get("/bots/{bot_id}/connectors")
async def list_bot_connectors(
    bot_id: int,
    current_user: dict = Depends(get_current_key_or_user),
    db: Session = Depends(get_db),
):
    """List all knowledge connectors for a bot."""
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == current_user["tenant_id"]).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    connectors = db.query(KnowledgeConnector).filter(KnowledgeConnector.bot_id == bot_id).all()
    return [
        {
            "id": c.id, "bot_id": c.bot_id, "connector_type": c.connector_type,
            "source_config": c.source_config, "last_sync_status": c.last_sync_status,
            "last_sync_at": c.last_sync_at.isoformat() + "Z" if hasattr(c, "last_sync_at") and c.last_sync_at else None,
            "created_at": c.created_at.isoformat() + "Z" if c.created_at else None,
        }
        for c in connectors
    ]


@router.post("/bots/{bot_id}/connectors")
async def create_bot_connector(
    bot_id: int,
    payload: ConnectorCreate,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_key_or_user),
    db: Session = Depends(get_db),
):
    """Create a new connector (website/drive) and trigger an initial sync."""
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == current_user["tenant_id"]).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    mgr = ConnectorManager(db)
    connector = mgr.create_connector(bot_id, payload.connector_type, payload.source_config)
    # Kick off initial sync in background
    background_tasks.add_task(mgr.run_sync_job, connector.id)
    return {"id": connector.id, "status": "success", "sync": "pending"}


@router.get("/connectors/{connector_id}")
async def get_connector(
    connector_id: int,
    current_user: dict = Depends(get_current_key_or_user),
    db: Session = Depends(get_db),
):
    connector = db.query(KnowledgeConnector).filter(KnowledgeConnector.id == connector_id).first()
    if not connector:
        raise HTTPException(status_code=404, detail="Connector not found")
    return connector


@router.delete("/connectors/{connector_id}")
async def delete_connector(
    connector_id: int,
    current_user: dict = Depends(get_current_key_or_user),
    db: Session = Depends(get_db),
):
    connector = db.query(KnowledgeConnector).filter(KnowledgeConnector.id == connector_id).first()
    if not connector:
        raise HTTPException(status_code=404, detail="Connector not found")
    assistant_id = f"tenant_{current_user['tenant_id']}_bot{connector.bot.tenant_bot_index}" if hasattr(connector, 'bot') and connector.bot else None
    db.delete(connector); db.commit()
    if assistant_id:
        await rag_service_client.clear_cache(assistant_id)
    return {"status": "deleted"}


@router.post("/connectors/{connector_id}/sync")
async def trigger_connector_sync(
    connector_id: int,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_key_or_user),
    db: Session = Depends(get_db),
):
    """Trigger an on-demand re-sync for a connector by its ID."""
    connector = db.query(KnowledgeConnector).filter(KnowledgeConnector.id == connector_id).first()
    if not connector:
        raise HTTPException(status_code=404, detail="Connector not found")
    connector.last_sync_status = "pending"
    db.commit()
    mgr = ConnectorManager(db)
    background_tasks.add_task(mgr.run_sync_job, connector_id)
    return {"status": "sync_started"}


@router.post("/connectors/sync/{connector_type}")
async def sync_by_type(
    connector_type: str,
    payload: dict,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_key_or_user),
    db: Session = Depends(get_db),
):
    """
    Generic endpoint for the Integrations Hub UI.
    Creates or updates a connector of a specific type and triggers sync.
    """
    assistant_id = payload.get("assistant_id")
    if not assistant_id:
        raise HTTPException(status_code=400, detail="assistant_id is required")

    # Resolve bot from assistant_id (e.g., tenant_1_bot1)
    try:
        tenant_id = current_user["tenant_id"]
        bot_index = int(assistant_id.split("_bot")[-1])
        bot = db.query(Bot).filter(Bot.tenant_id == tenant_id, Bot.tenant_bot_index == bot_index).first()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid assistant_id format")

    if not bot:
        raise HTTPException(status_code=404, detail="Assistant not found")

    mgr = ConnectorManager(db)
    # Check if connector already exists for this bot
    existing = db.query(KnowledgeConnector).filter(
        KnowledgeConnector.bot_id == bot.id,
        KnowledgeConnector.connector_type == connector_type
    ).first()

    if existing:
        existing.source_config = payload
        existing.last_sync_status = "pending"
        db.commit()
        conn_id = existing.id
    else:
        connector = mgr.create_connector(bot.id, connector_type, payload)
        conn_id = connector.id

    background_tasks.add_task(mgr.run_sync_job, conn_id)
    return {"status": "success", "connector_id": conn_id}


# ─── Sync shorthands (KnowledgeConnectors.tsx uses these) ────────────────────

@router.post("/sync/website")
async def sync_website(
    payload: SyncWebsiteRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_key_or_user),
    db: Session = Depends(get_db),
):
    """Create-or-update a website connector and trigger a sync."""
    bot = db.query(Bot).filter(Bot.id == payload.bot_id, Bot.tenant_id == current_user["tenant_id"]).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    # Reuse or create connector
    existing = db.query(KnowledgeConnector).filter(
        KnowledgeConnector.bot_id == payload.bot_id,
        KnowledgeConnector.connector_type == "website",
    ).first()
    if existing:
        existing.source_config = {"url": payload.url}
        existing.last_sync_status = "pending"
        db.commit()
        conn_id = existing.id
    else:
        mgr = ConnectorManager(db)
        c = mgr.create_connector(payload.bot_id, "website", {"url": payload.url})
        conn_id = c.id
    mgr = ConnectorManager(db)
    background_tasks.add_task(mgr.run_sync_job, conn_id)
    return {"status": "success", "connector_id": conn_id}


@router.post("/sync/drive")
async def sync_drive(
    payload: SyncDriveRequest,
    current_user: dict = Depends(get_current_key_or_user),
    db: Session = Depends(get_db),
):
    """Create a Google Drive connector entry (sync handled by Drive OAuth flow)."""
    bot = db.query(Bot).filter(Bot.id == payload.bot_id, Bot.tenant_id == current_user["tenant_id"]).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    mgr = ConnectorManager(db)
    connector = mgr.create_connector(payload.bot_id, "drive", {"drive_url": payload.drive_url})
    return {"status": "connector_created", "connector_id": connector.id,
            "message": "Google Drive connector registered. Full OAuth sync requires additional setup."}


# ─── Google OAuth Handshake ──────────────────────────────────────────────────

@router.get("/connectors/google/authorize")
async def google_authorize(
    bot_id: int,
    connector_type: str = "gdrive", # gdrive, gmail, or gsheets
    current_user: dict = Depends(get_current_key_or_user),
    db: Session = Depends(get_db)
):
    """Start the Google OAuth flow."""
    # 1. Verification
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.tenant_id == current_user["tenant_id"]).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")

    # 2. Setup Flow
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise HTTPException(status_code=500, detail="Google OAuth credentials not configured on server.")

    # We use a dummy client config dict since we are reading from env
    client_config = {
        "web": {
            "client_id": client_id,
            "project_id": "vocalis-rag",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
            "client_secret": client_secret
        }
    }

    scopes = [
        'https://www.googleapis.com/auth/drive.readonly',
        'https://www.googleapis.com/auth/gmail.readonly'
    ]

    flow = Flow.from_client_config(
        client_config,
        scopes=scopes,
        redirect_uri=f"{os.getenv('BFF_SERVICE_URL', 'http://localhost:8000')}/api/connectors/google/callback"
    )

    # 3. Generate Auth URL
    # Include state to track bot_id and connector_type
    state_payload = {"bot_id": bot_id, "connector_type": connector_type}
    state_str = json.dumps(state_payload)
    
    authorization_url, _ = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        state=state_str,
        prompt='consent'
    )

    return {"authorization_url": authorization_url}


@router.get("/connectors/google/callback")
async def google_callback(
    code: str,
    state: str,
    db: Session = Depends(get_db)
):
    """Handle Google OAuth callback and save the refresh token."""
    try:
        state_data = json.loads(state)
        bot_id = state_data["bot_id"]
        connector_type = state_data["connector_type"]
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid state parameter.")

    # 1. Exchange code for tokens
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    
    client_config = {
        "web": {
            "client_id": client_id,
            "project_id": "vocalis-rag",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "client_secret": client_secret
        }
    }

    flow = Flow.from_client_config(
        client_config,
        scopes=['https://www.googleapis.com/auth/drive.readonly', 'https://www.googleapis.com/auth/gmail.readonly'],
        redirect_uri=f"{os.getenv('BFF_SERVICE_URL', 'http://localhost:8000')}/api/connectors/google/callback"
    )

    flow.fetch_token(code=code)
    credentials = flow.credentials

    if not credentials.refresh_token:
        logger.warning(f"No refresh token returned for bot {bot_id}. User may need to re-consent.")
        # Some users might already be authenticated, but we need the refresh token.
        # However, for now we will continue and tell the user if it fails.

    # 2. Save or updating the connector
    mgr = ConnectorManager(db)
    existing = db.query(KnowledgeConnector).filter(
        KnowledgeConnector.bot_id == bot_id,
        KnowledgeConnector.connector_type == connector_type
    ).first()

    source_config = {
        "refresh_token": credentials.refresh_token or credentials.token,
        "is_oauth": True,
        "email": getattr(credentials, 'id_token', {}).get('email', 'Connected Account')
    }

    if existing:
        # Merge config
        new_config = existing.source_config.copy() if existing.source_config else {}
        new_config.update(source_config)
        existing.source_config = new_config
        existing.last_sync_status = "pending"
        db.commit()
        conn_id = existing.id
    else:
        connector = mgr.create_connector(bot_id, connector_type, source_config)
        conn_id = connector.id

    return {
        "status": "success",
        "message": f"Google {connector_type} linked successfully!",
        "connector_id": conn_id
    }


# ─── Tenant-level data sources view ──────────────────────────────────────────

@router.get("/tenant/data-sources")
async def list_tenant_data_sources(
    current_user: dict = Depends(get_current_key_or_user),
    db: Session = Depends(get_db),
):
    """List all data sources across all bots for this tenant."""
    tenant_id = current_user["tenant_id"]
    sources = (
        db.query(DataSource)
        .join(Bot, DataSource.bot_id == Bot.id)
        .filter(Bot.tenant_id == tenant_id)
        .order_by(DataSource.uploaded_at.desc())
        .limit(100)
        .all()
    )
    return [
        {
            "id": s.id,
            "bot_id": s.bot_id,
            "bot_name": s.bot.name if s.bot else "Unknown",
            "source_type": s.source_type,
            "source_name": s.source_name,
            "status": s.status,
            "error_message": s.error_message,
            "uploaded_at": s.uploaded_at.isoformat() + "Z" if s.uploaded_at else None,
        }
        for s in sources
    ]


@router.delete("/data-sources/{ds_id}")
async def delete_data_source(
    ds_id: int,
    current_user: dict = Depends(get_current_key_or_user),
    db: Session = Depends(get_db),
):
    """Delete a data source record and its RAG vectors."""
    try:
        tenant_id = current_user["tenant_id"]
        ds = (
            db.query(DataSource)
            .join(Bot, DataSource.bot_id == Bot.id)
            .filter(DataSource.id == ds_id, Bot.tenant_id == tenant_id)
            .first()
        )
        if not ds:
            raise HTTPException(status_code=404, detail="Data source not found")
        
        bot = ds.bot
        source_name = ds.source_name # Save before delete
        assistant_id = f"tenant_{tenant_id}_bot{bot.tenant_bot_index}" if bot else tenant_id
        
        # 1. Delete from RAG Service first (so we have the name/ID)
        try:
            logger.info(f"Shredding vectors for DS {ds_id} (Source: {source_name}) in assistant {assistant_id}")
            await rag_service_client.delete_datasource(
                tenant_id=str(tenant_id),
                data_source_id=ds_id,
                source_name=source_name
            )
            await rag_service_client.clear_cache(assistant_id)
        except Exception as rag_err:
            logger.error(f"Failed to shred RAG vectors for DS {ds_id}: {rag_err}")
            # We continue with DB deletion even if RAG fails, but we log it
            
        # 2. Delete from Database
        db.delete(ds)
        db.commit()
        
        return {"status": "success", "message": "Data source and associated vectors deleted"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Critical error deleting data source {ds_id}")
        raise HTTPException(status_code=500, detail=str(e))
