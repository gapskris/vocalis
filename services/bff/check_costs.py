import os
import sys
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine, func

# Add project root to path
sys.path.append(os.getcwd())

from services.bff.database import DATABASE_URL
from services.bff.models import Bot, Conversation, Message, UsageRecord, Tenant

def check_db():
    print(f"Connecting to: {DATABASE_URL}")
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        tenants = db.query(Tenant).all()
        print(f"\n--- Tenants ({len(tenants)}) ---")
        for t in tenants:
            print(f"ID: {t.id} | Name: {t.name}")
            
            bots = db.query(Bot).filter(Bot.tenant_id == t.id).all()
            print(f"  Bots: {len(bots)}")
            for bot in bots:
                # Count queries
                query_count = (
                    db.query(func.count(Message.id))
                    .join(Conversation)
                    .filter(Conversation.bot_id == bot.id, Message.role == "user")
                    .scalar() or 0
                )
                
                # Count bot responses
                resp_count = (
                    db.query(func.count(Message.id))
                    .join(Conversation)
                    .filter(Conversation.bot_id == bot.id, Message.role == "bot")
                    .scalar() or 0
                )
                
                # Check UsageRecords
                usage_total = (
                    db.query(func.sum(UsageRecord.amount))
                    .filter(UsageRecord.bot_id == bot.id)
                    .scalar() or 0
                )
                
                print(f"    - Bot ID: {bot.id} | Name: {bot.name}")
                print(f"      Queries (user): {query_count}")
                print(f"      Responses (bot): {resp_count}")
                print(f"      UsageRecord Sum: ${usage_total}")
                
                # Check random conversation to see if it even has bot_id
                conv = db.query(Conversation).filter(Conversation.bot_id == bot.id).first()
                if conv:
                    print(f"      Example Conv ID: {conv.id} | Tenant ID: {conv.tenant_id}")
                else:
                    print(f"      No conversations found for this bot.")

    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    check_db()
