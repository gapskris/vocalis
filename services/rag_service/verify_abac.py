import requests
import json
import time
import os

RAG_URL = "http://127.0.0.1:8006"
TEST_TENANT = "abac_test_tenant"
API_KEY = "bR3MT6VNCQQgi7cz-i4hxhLEccvvVZf97dIMHAkTvOc"
HEADERS = {"X-API-Key": API_KEY}

def test_abac_isolation():
    print("=== Phase 102: Fine-Grained ABAC Verification ===")
    
    # 1. Cleanup old data
    print("[*] Cleaning up old test data...")
    requests.delete(f"{RAG_URL}/delete_bot_data", params={"tenant_id": TEST_TENANT}, headers=HEADERS)
    
    # 2. Ingest "Legal" Document
    print("[*] Ingesting Legal document...")
    legal_meta = json.dumps({"dept": "legal"})
    with open("legal.txt", "rb") as f:
        r = requests.post(f"{RAG_URL}/ingest_file", files={"file": f}, data={
            "tenant_id": TEST_TENANT,
            "extra_metadata": legal_meta
        }, headers=HEADERS)
        print(f"[*] Ingest Legal Response: {r.status_code} - {r.text}")
    
    # 3. Ingest "Engineering" Document
    print("[*] Ingesting Engineering document...")
    eng_meta = json.dumps({"dept": "engineering"})
    with open("engineering.txt", "rb") as f:
        r = requests.post(f"{RAG_URL}/ingest_file", files={"file": f}, data={
            "tenant_id": TEST_TENANT,
            "extra_metadata": eng_meta
        }, headers=HEADERS)
        print(f"[*] Ingest Eng Response: {r.status_code} - {r.text}")
    
    print("[*] Waiting for indexing (5s)...")
    time.sleep(5)
    
    # 4. Query as Legal User
    print("\n[TEST] Querying as 'dept: legal'...")
    resp_legal = requests.post(f"{RAG_URL}/query", data={
        "query": "What are the policies or specs?",
        "assistant": TEST_TENANT,
        "user_metadata": json.dumps({"dept": "legal"})
    }, headers=HEADERS).json()
    
    legal_results = [r['source'] for r in resp_legal.get("results", [])]
    print(f"[*] Results: {legal_results}")
    
    # 5. Query as Engineering User
    print("\n[TEST] Querying as 'dept: engineering'...")
    resp_eng = requests.post(f"{RAG_URL}/query", data={
        "query": "What are the policies or specs?",
        "assistant": TEST_TENANT,
        "user_metadata": json.dumps({"dept": "engineering"})
    }, headers=HEADERS).json()
    
    eng_results = [r['source'] for r in resp_eng.get("results", [])]
    print(f"[*] Results: {eng_results}")
    
    # Validation logic
    success = True
    if any("engineering" in str(s).lower() for s in legal_results):
        print("❌ FAILURE: Legal user saw Engineering data!")
        success = False
    elif not any("legal" in str(s).lower() for s in legal_results):
        print("❓ WARNING: Legal user saw NO data (check indexing).")
        success = False
    else:
        print("✅ SUCCESS: Legal isolation confirmed.")

    if any("legal" in str(s).lower() for s in eng_results):
        print("❌ FAILURE: Engineering user saw Legal data!")
        success = False
    elif not any("engineering" in str(s).lower() for s in eng_results):
         print("❓ WARNING: Engineering user saw NO data.")
         success = False
    else:
        print("✅ SUCCESS: Engineering isolation confirmed.")
        
    if success:
        print("\n🏆 PHASE 102 VERIFIED: Fine-Grained ABAC is operational.")
    else:
        print("\n❌ PHASE 102 FAILED: Isolation breach or missing data detected.")

if __name__ == "__main__":
    test_abac_isolation()
