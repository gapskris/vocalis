import httpx
import json
import time

BFF_URL = "http://localhost:8003"
API_KEY = "tc_test_key_123456"
ASSISTANT_ID = "tenant_1_bot2"

HEADERS = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}

CONNECTORS_TO_TEST = [
    {
        "type": "gmail",
        "payload": {
            "assistant_id": ASSISTANT_ID,
            "gmail_labels": "Support, Feedback"
        }
    },
    {
        "type": "discord",
        "payload": {
            "assistant_id": ASSISTANT_ID,
            "discord_token": "mock_discord_token",
            "discord_channels": "123456789"
        }
    },
    {
        "type": "gsheets",
        "payload": {
            "assistant_id": ASSISTANT_ID,
            "spreadsheet_id": "1abc123_mock_id"
        }
    },
    {
        "type": "confluence",
        "payload": {
            "assistant_id": ASSISTANT_ID,
            "confluence_domain": "mock.atlassian.net",
            "space_key": "DS",
            "confluence_email": "test@example.com",
            "confluence_token": "mock_atlassian_token"
        }
    }
]

def test_connector_sync(conn_type, payload):
    url = f"{BFF_URL}/api/connectors/sync/{conn_type}"
    print(f"\n[Testing] {conn_type.upper()} via {url}")
    
    try:
        resp = httpx.post(url, headers=HEADERS, json=payload, timeout=10.0)
        print(f"Status: {resp.status_code}")
        print(f"Response: {resp.json()}")
        return resp.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    success_count = 0
    for conn in CONNECTORS_TO_TEST:
        if test_connector_sync(conn["type"], conn["payload"]):
            success_count += 1
    
    print(f"\n[Result] {success_count}/{len(CONNECTORS_TO_TEST)} connectors wired successfully.")
