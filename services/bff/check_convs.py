
from database import SessionLocal
from models import Bot, Conversation, Message
from sqlalchemy import func

def check_db():
    db = SessionLocal()
    try:
        bots = db.query(Bot).all()
        print(f"Total Bots: {len(bots)}")
        for b in bots:
            conv_count = db.query(Conversation).filter(Conversation.bot_id == b.id).count()
            # Try to fetch messages now that the column exists
            msg_count = db.query(Message).join(Conversation).filter(Conversation.bot_id == b.id).count()
            print(f"Bot ID: {b.id}, Name: {b.name}, Tenant: {b.tenant_id}, Conversations: {conv_count}, Messages: {msg_count}")
        
    finally:
        db.close()

if __name__ == "__main__":
    check_db()
