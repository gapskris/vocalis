import sys
import os

# Set up paths to import bff code
sys.path.append(os.path.abspath('c:\\DataScience\\Vocalis_cursor_LangChain_antiGravity\\services\\bff'))

from fastapi.testclient import TestClient
from main import app
from core.security import get_current_user

# Mock the current user dependency
def override_get_current_user():
    return {
        "user_id": 1,
        "tenant_id": 1,
        "role": "admin",
        "email": "test@vocalis.io"
    }

app.dependency_overrides[get_current_user] = override_get_current_user

client = TestClient(app)

print("Testing GET /api/bots/12")
response = client.get("/api/bots/12")
print(f"Status: {response.status_code}")
if response.status_code != 200:
    print(f"Response: {response.text}")

print("Testing GET /api/bots/12/conversations")
response2 = client.get("/api/bots/12/conversations")
print(f"Status: {response2.status_code}")
if response2.status_code != 200:
    print(f"Response: {response2.text}")
