from database import SessionLocal
from models import Bot, DataSource, KnowledgeConnector
from sqlalchemy import func

db = SessionLocal()
tenant_id = 1

ds_count = (
    db.query(func.count(DataSource.id))
    .join(Bot, DataSource.bot_id == Bot.id)
    .filter(Bot.tenant_id == tenant_id)
    .scalar() or 0
)
kc_count = (
    db.query(func.count(KnowledgeConnector.id))
    .join(Bot, KnowledgeConnector.bot_id == Bot.id)
    .filter(Bot.tenant_id == tenant_id)
    .scalar() or 0
)
total_documents = ds_count + kc_count
print(f"Tenant {tenant_id} Metrics:")
print(f"DS Count: {ds_count}")
print(f"KC Count: {kc_count}")
print(f"Total Documents: {total_documents}")

# Check individual bots' counts
bots = db.query(Bot).filter(Bot.tenant_id == tenant_id).all()
for bot in bots:
    bc_ds = db.query(func.count(DataSource.id)).filter(DataSource.bot_id == bot.id).scalar() or 0
    bc_kc = db.query(func.count(KnowledgeConnector.id)).filter(KnowledgeConnector.bot_id == bot.id).scalar() or 0
    print(f"Bot '{bot.name}' (ID {bot.id}): DS={bc_ds}, KC={bc_kc}, Total={bc_ds + bc_kc}")
