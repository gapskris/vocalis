import sys, os
sys.path.append(os.path.abspath('c:\\DataScience\\Vocalis_cursor_LangChain_antiGravity\\services\\bff'))

from fastapi.testclient import TestClient
from main import app
from core.security import get_current_user

def override_get_current_user():
    return {
        'user_id': 1,
        'tenant_id': 1,
        'role': 'admin',
        'email': 'test@vocalis.io'
    }

app.dependency_overrides[get_current_user] = override_get_current_user
client = TestClient(app)

print('Testing GET /api/bots/1')
try:
    resp = client.get('/api/bots/1')
    print(f'Status: {resp.status_code}')
    print(f'Response: {resp.text}')
except Exception as e:
    import traceback
    traceback.print_exc()

print('Testing GET /api/bots/1/conversations')
try:
    resp2 = client.get('/api/bots/1/conversations')
    print(f'Status: {resp2.status_code}')
    print(f'Response: {resp2.text}')
except Exception as e:
    import traceback
    traceback.print_exc()
