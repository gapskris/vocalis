import httpx
import json
from loguru import logger

BASE_URL = "http://localhost:8006"
# RAG_API_KEY from .env
API_KEY = "bR3MT6VNCQQgi7cz-i4hxhLEccvvVZf97dIMHAkTvOc"

headers = {
    "X-API-Key": API_KEY
}

def test_sync_email():
    logger.info("Testing /sync/email (Gmail)...")
    data = {
        "tenant_id": "test_tenant_phase2",
        "platform": "gmail",
        "filters": "Support",
        "connector_id": 1001
    }
    resp = httpx.post(f"{BASE_URL}/sync/email", data=data, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "success"
    logger.success("Gmail sync test passed")

def test_sync_discord():
    logger.info("Testing /sync/discord...")
    data = {
        "tenant_id": "test_tenant_phase2",
        "discord_token": "dev-token-123",
        "channels": "123456",
        "connector_id": 1002
    }
    resp = httpx.post(f"{BASE_URL}/sync/discord", data=data, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "success"
    logger.success("Discord sync test passed")

def test_sync_tabular():
    logger.info("Testing /sync/tabular (Sheets)...")
    data = {
        "tenant_id": "test_tenant_phase2",
        "platform": "gsheets",
        "source_id": "sheet-id-456",
        "connector_id": 1003
    }
    resp = httpx.post(f"{BASE_URL}/sync/tabular", data=data, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "success"
    logger.success("Sheets sync test passed")

def test_sync_docs():
    logger.info("Testing /sync/docs (Confluence)...")
    data = {
        "tenant_id": "test_tenant_phase2",
        "platform": "confluence",
        "domain": "test.atlassian.net",
        "email": "test@example.com",
        "api_token": "tok-789",
        "source_id": "SPACE",
        "connector_id": 1004
    }
    resp = httpx.post(f"{BASE_URL}/sync/docs", data=data, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "success"
    logger.success("Confluence sync test passed")

def test_sync_forms():
    logger.info("Testing /sync/forms (Typeform)...")
    data = {
        "tenant_id": "test_tenant_phase2",
        "platform": "typeform",
        "form_id": "frm-abc",
        "api_token": "type-tok",
        "connector_id": 1005
    }
    resp = httpx.post(f"{BASE_URL}/sync/forms", data=data, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "success"
    logger.success("Typeform sync test passed")

if __name__ == "__main__":
    try:
        test_sync_email()
        test_sync_discord()
        test_sync_tabular()
        test_sync_docs()
        test_sync_forms()
        logger.success("All Phase 2 Integration Tests Passed!")
    except Exception as e:
        logger.error(f"Tests failed: {e}")
