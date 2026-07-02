import asyncio
import os
import sys

# Set up path to find database and models
sys.path.append(os.path.join(os.getcwd(), 'services', 'bff'))

from database import SessionLocal
from routers.superadmin import list_all_bots, get_platform_metrics

async def test_superadmin_api():
    db = SessionLocal()
    # Mock super-admin user
    user = {
        'tenant_id': 1,
        'user_id': 1,
        'role': 'super_admin'
    }
    
    print("Testing Super-Admin API...")
    print("-" * 30)
    
    try:
        # 1. Test list_all_bots
        bots = await list_all_bots(skip=0, limit=100, current_user=user, db=db)
        print("Bot List (Super-Admin):")
        print("ID | Name | Docs | Users")
        for b in bots:
            print(f"{b['id']} | {b['name']} | {b['data_sources_count']} | {b['unique_users']}")
        
        # 2. Test get_platform_metrics
        metrics = await get_platform_metrics(current_user=user, db=db)
        print("\nPlatform Metrics:")
        print(f"Total Documents (DS + Conn): {metrics['total_documents']}")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(test_superadmin_api())
