import httpx
import sys

BASE_URL = "http://localhost:8003" # BFF URL

# Use a valid token for tenant admin (I'll try to find one or use the login if I have credentials)
# Actually, I can check the logs for a recent token or just use the superadmin token if available.
# But I can also just run a python snippet that uses SessionLocal to call the logic directly if I can't reach the API.
# However, testing the API is better to verify the schema stripping issue.

def test_bots_endpoint(token, endpoint="/api/bots"):
    print(f"Testing {endpoint}...")
    headers = {"Authorization": f"Bearer {token}"}
    try:
        with httpx.Client(timeout=10) as client:
            resp = client.get(f"{BASE_URL}{endpoint}", headers=headers)
            if resp.status_code != 200:
                print(f"❌ Error: {resp.status_code}")
                print(resp.text)
                return
            
            data = resp.json()
            if not data:
                print("⚠️ No bots found.")
                return
                
            for bot in data:
                print(f"Bot: {bot.get('name')} (ID: {bot.get('id')})")
                print(f"  - Convs: {bot.get('conversation_count')}")
                print(f"  - Users: {bot.get('unique_users')}")
                print(f"  - Msgs:  {bot.get('total_messages')}")
                print(f"  - Docs:  {bot.get('data_sources_count')}")
                
                # Assertions
                fields = ['conversation_count', 'unique_users', 'total_messages', 'data_sources_count']
                for f in fields:
                    if f not in bot:
                        print(f"❌ Missing field: {f}")
                    elif bot[f] is None:
                        print(f"❌ Field {f} is None")
            
            print("✅ Finished testing endpoint.")
    except Exception as e:
        print(f"❌ Exception: {e}")

if __name__ == "__main__":
    # If I don't have a token, I'll try to login
    # Gopal Krishna (Tenant Admin): gopal@vocalis.io / Gopal123 (guessing from earlier logs if I saw any)
    # Actually, I'll use the superadmin token since it has access to both.
    # superadmin@vocalis.io / SuperAdmin123
    
    print("Logging in...")
    try:
        with httpx.Client() as client:
            login_resp = client.post(f"{BASE_URL}/api/auth/login", json={"email": "superadmin@vocalis.io", "password": "SuperAdmin123"})
            if login_resp.status_code == 200:
                token = login_resp.json().get("access_token")
                print("✅ Logged in.")
                test_bots_endpoint(token, "/api/bots") # Tenant-admin view
                test_bots_endpoint(token, "/api/super-admin/bots") # Superadmin view
            else:
                print(f"❌ Login failed: {login_resp.status_code}")
                print(login_resp.text)
    except Exception as e:
        print(f"❌ Login Exception: {e}")
