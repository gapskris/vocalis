import httpx
import sys
import argparse
import time

BASE_URL = "http://localhost:8006"
RAG_API_KEY = "bR3MT6VNCQQgi7cz-i4hxhLEccvvVZf97dIMHAkTvOc"

def trigger_sync(connector_type, tenant_id, payload_extra=None):
    print(f"🚀 Triggering {connector_type} sync for {tenant_id}...")
    
    url = f"{BASE_URL}/sync/{'email' if connector_type == 'gmail' else connector_type}"
    
    data = {
        "tenant_id": tenant_id,
        "connector_id": 999, # Dummy ID for testing
    }
    
    if connector_type == 'gmail':
        data["platform"] = "gmail"
        data["filters"] = "Inbox"
    elif connector_type == 'drive':
        data["folder_id"] = "mock_folder_123"
    elif connector_type == 'gsheets':
        url = f"{BASE_URL}/sync/tabular"
        data["platform"] = "gsheets"
        data["source_id"] = "mock_sheet_123"
    
    if payload_extra:
        data.update(payload_extra)
        
    headers = {"X-API-Key": RAG_API_KEY}
    
    try:
        with httpx.Client(timeout=30) as client:
            resp = client.post(url, data=data, headers=headers)
            print(f"Response Code: {resp.status_code}")
            print(f"Response Body: {resp.text}")
            return resp.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Debug Google Connectors")
    parser.add_argument("--type", choices=["gmail", "drive", "gsheets"], required=True)
    parser.add_argument("--tenant", default="debug_tenant")
    parser.add_argument("--connector-id", type=int, default=999)
    
    args = parser.parse_args()
    
    # Update payload to include specific connector_id
    success = trigger_sync(args.type, args.tenant, payload_extra={"connector_id": args.connector_id})
    if success:
        print(f"✅ {args.type.capitalize()} sync triggered successfully (check RAG logs for mock docs ingestion)")
    else:
        print(f"❌ Failed to trigger {args.type} sync")
