import asyncio
import os
import sys

# Set up path to find database and models
sys.path.append(os.path.join(os.getcwd(), 'services', 'bff'))

from database import SessionLocal
from models import User
from routers.bots import list_bots

async def test_api_response():
    db = SessionLocal()
    # Mock user for Tenant 1
    user = {
        'tenant_id': 1,
        'user_id': 1,
        'role': 'admin'
    }
    
    try:
        results = await list_bots(skip=0, limit=100, current_user=user, db=db)
        print("API Response for Tenant 1:")
        print("ID | Name | Docs Count")
        print("-" * 30)
        for b in results:
            print(f"{b['id']} | {b['name']} | {b['data_sources_count']}")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(test_api_response())
