import sys
sys.path.append("c:\\DataScience\\Vocalis_cursor_LangChain_antiGravity\\services\\bff")
from core.database import SessionLocal
from models.bot import Bot

db = SessionLocal()
b = db.query(Bot).filter(Bot.id==1).first()
print(f"Bot {b.id} name: {b.name}")
print(f"Bot {b.id} is_public: {b.is_public}")
