from database import SessionLocal
from models import Bot, DataSource, KnowledgeConnector, Conversation, User
from sqlalchemy import func
import json

db = SessionLocal()

bot_id_to_check = 1

conv_sub = db.query(Conversation.bot_id.label("conv_bot_id"), func.count(Conversation.id).label("count")).group_by(Conversation.bot_id).subquery()
auth_users_sub = db.query(Conversation.bot_id.label("auth_bot_id"), func.count(func.distinct(Conversation.user_id)).label("auth_users")).filter(Conversation.user_id.isnot(None)).group_by(Conversation.bot_id).subquery()
anon_users_sub = db.query(Conversation.bot_id.label("anon_bot_id"), func.count(func.distinct(Conversation.session_id)).label("anon_users")).filter(Conversation.session_id.isnot(None), Conversation.user_id.is_(None)).group_by(Conversation.bot_id).subquery()
ds_sub = db.query(DataSource.bot_id.label("ds_bot_id"), func.count(DataSource.id).label("count")).group_by(DataSource.bot_id).subquery()
conn_sub = db.query(KnowledgeConnector.bot_id.label("conn_bot_id"), func.count(KnowledgeConnector.id).label("count")).group_by(KnowledgeConnector.bot_id).subquery()

query = db.query(
    Bot,
    func.coalesce(conv_sub.c.count, 0).label("conversation_count"),
    (func.coalesce(auth_users_sub.c.auth_users, 0) + func.coalesce(anon_users_sub.c.anon_users, 0)).label("unique_users"),
    (func.coalesce(ds_sub.c.count, 0) + func.coalesce(conn_sub.c.count, 0)).label("data_sources_count")
).outerjoin(conv_sub, Bot.id == conv_sub.c.conv_bot_id
).outerjoin(auth_users_sub, Bot.id == auth_users_sub.c.auth_bot_id
).outerjoin(anon_users_sub, Bot.id == anon_users_sub.c.anon_bot_id
).outerjoin(ds_sub, Bot.id == ds_sub.c.ds_bot_id
).outerjoin(conn_sub, Bot.id == conn_sub.c.conn_bot_id
).filter(Bot.id == bot_id_to_check)

result = query.first()
if result:
    bot, conv_count, unique_users, ds_count = result
    print(f"Bot: {bot.name}")
    print(f"Conversation Count: {conv_count}")
    print(f"Unique Users: {unique_users}")
    print(f"Data Sources Count: {ds_count}")
else:
    print("Bot not found")
