"""
Initial schema migration - Create all base tables
"""

def up(engine):
    """Apply migration"""
    from models import Base
    Base.metadata.create_all(bind=engine)
    print("Created initial schema")

def down(engine):
    """Rollback migration"""
    from models import Base
    Base.metadata.drop_all(bind=engine)
    print("Dropped initial schema")
