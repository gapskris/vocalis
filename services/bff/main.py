from contextlib import asynccontextmanager
from core.config import settings
from datetime import datetime
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler
import sys
import uvicorn
import os

# ZENITH: Path injection for shared logic
# Ensures BFF can import components from llm-router (router_logic)
base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
router_path = os.path.join(base_dir, "services", "llm-router")
if os.path.exists(router_path) and router_path not in sys.path:
    sys.path.append(router_path)

from database import init_db, SessionLocal, engine
from core.limiter import limiter
from core.background_jobs import perform_sentiment_analysis, cluster_tenant_trends, sync_knowledge_connectors, run_automated_compliance_purge
from utils.audit import cleanup_audit_logs
from utils.logger import logger, setup_logging
from routers import auth, bots, chat, admin, voice, connectors, superadmin, voice_bridge, internal, public, tasks, workspace, developer, scim, whatsapp, email_incoming

# Initialize structured logging
setup_logging()

# Environment Configuration
ENVIRONMENT = settings.ENVIRONMENT
SENTRY_DSN = settings.SENTRY_DSN

if SENTRY_DSN:
    sentry_sdk.init(dsn=SENTRY_DSN, integrations=[FastApiIntegration()], traces_sample_rate=1.0, environment=ENVIRONMENT)

# Lifespan Handler
scheduler = AsyncIOScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup ---
    if settings.RAG_API_KEY == "dev-secret-key":
        logger.warning("[SECURITY] RAG_API_KEY is using the default 'dev-secret-key'. Rotate this before any production deployment.")
    
    init_db()
    
    # Disable scheduler during tests
    if "pytest" not in sys.modules and not settings.TEST_MODE:
        if not scheduler.running:
            scheduler.start()
        
        # Register Maintenance Jobs
        db = SessionLocal()
        try:
            retention = settings.AUDIT_LOG_RETENTION_DAYS
            scheduler.add_job(cleanup_audit_logs, "interval", days=1, args=[db, retention], id="audit_cleanup")
            scheduler.add_job(run_automated_compliance_purge, "interval", days=1, id="compliance_purge")
            scheduler.add_job(perform_sentiment_analysis, "interval", minutes=10, id="sentiment")
            scheduler.add_job(cluster_tenant_trends, "interval", hours=24, id="trends")
            scheduler.add_job(sync_knowledge_connectors, "interval", hours=6, id="knowledge_sync")
            logger.info("Registered periodic knowledge sync job (6h interval)")
        finally:
            db.close()

    try:
        from otel_prom import setup_otel_prom
        setup_otel_prom(app, sqlalchemy_engine=engine)
    except Exception:
        pass

    yield
    
    # --- Shutdown ---
    if scheduler.running:
        scheduler.shutdown()

app = FastAPI(title="Vocalis BFF API", version="1.1.0", lifespan=lifespan)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch all unhandled exceptions and return JSON."""
    logger.exception("Unhandled Exception")
    
    # In development, give more details to the frontend
    if ENVIRONMENT == "development":
        return JSONResponse(
            status_code=500,
            content={
                "detail": str(exc),
                "type": type(exc).__name__,
                "path": request.url.path
            }
        )
        
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred.", "type": type(exc).__name__}
    )

# Rate Limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Middleware: CORS
ALLOW_ORIGIN_REGEX = r"http://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[0-1])\.\d+\.\d+)(:\d+)?"
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=ALLOW_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from routers import auth, bots, chat, admin, voice, connectors, superadmin, voice_bridge, internal, public, tasks, workspace, developer, scim, whatsapp, email_incoming, tools_sandbox, superadmin_compliance, system_telemetry, tools

# Include Routers
app.include_router(auth.router)
app.include_router(bots.router)
app.include_router(chat.router)
app.include_router(admin.router)
app.include_router(voice.router)
app.include_router(connectors.router)
app.include_router(superadmin.router)
app.include_router(voice_bridge.router)
app.include_router(internal.router)
app.include_router(public.router)
app.include_router(tasks.router)
app.include_router(developer.router)
app.include_router(scim.router)
app.include_router(whatsapp.router)
app.include_router(email_incoming.router)
app.include_router(workspace.router)
app.include_router(tools_sandbox.router)
app.include_router(superadmin_compliance.router)
app.include_router(system_telemetry.router)
app.include_router(tools.router)

# Mount static files directory for public chat widget
import os
from fastapi.staticfiles import StaticFiles
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/health")
async def health():
    """Verify system health, including database connectivity."""
    db_status = "ok"
    try:
        from database import engine
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as e:
        logger.error(f"Health check failed: Database unreachable: {e}")
        db_status = "unreachable"
        
    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "database": db_status,
        "timestamp": datetime.utcnow().isoformat()
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=settings.PORT)
