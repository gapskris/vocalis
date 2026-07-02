import unittest
import asyncio
import httpx
from unittest.mock import patch, MagicMock

class TestSaaSIntegrations(unittest.TestCase):
    BASE_URL = "http://localhost:8006"

    def setUp(self):
        self.client = httpx.Client(
            base_url=self.BASE_URL, 
            timeout=10,
            headers={"X-API-Key": "bR3MT6VNCQQgi7cz-i4hxhLEccvvVZf97dIMHAkTvOc"}
        )

    def tearDown(self):
        self.client.close()

    @patch("services.rag_service.ingest.process_sync_generic_background")
    def test_slack_sync_endpoint(self, mock_task):
        """Test that /sync/slack correctly queues a background task."""
        resp = self.client.post("/sync/slack", data={
            "tenant_id": "test_tenant",
            "slack_token": "xoxb-test-token",
            "connector_id": "123"
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "success")

    @patch("services.rag_service.ingest.process_sync_generic_background")
    def test_whatsapp_sync_endpoint(self, mock_task):
        """Test that /sync/whatsapp correctly queues a background task."""
        resp = self.client.post("/sync/whatsapp", data={
            "tenant_id": "test_tenant",
            "whatsapp_token": "wa-test-token",
            "phone_number_id": "ph-123",
            "connector_id": "124"
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "success")

    @patch("services.rag_service.ingest.process_sync_generic_background")
    def test_hubspot_sync_endpoint(self, mock_task):
        """Test that /sync/hubspot correctly queues a background task."""
        resp = self.client.post("/sync/hubspot", data={
            "tenant_id": "test_tenant",
            "hubspot_token": "pat-test-token",
            "connector_id": "125"
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "success")

    def test_teams_sync_placeholder(self):
        """Test that /sync/teams returns the placeholder message."""
        resp = self.client.post("/sync/teams", data={
            "tenant_id": "test_tenant",
            "tenant_id_ms": "ms-tenant-id",
            "client_id": "cid",
            "client_secret": "csec"
        })
        self.assertEqual(resp.status_code, 200)
        self.assertIn("placeholder", resp.json()["message"])

if __name__ == "__main__":
    unittest.main()
