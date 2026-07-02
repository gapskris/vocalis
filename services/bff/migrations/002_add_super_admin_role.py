"""
Migration: Add conversation feedback table
"""

def up(engine):
    """Apply migration"""
    from sqlalchemy import text
    
    with engine.connect() as conn:
        # Create conversation_feedback table
        try:
            conn.execute(text("""
                CREATE TABLE conversation_feedback (
                    id SERIAL PRIMARY KEY,
                    conversation_id INTEGER NOT NULL,
                    feedback_by INTEGER,
                    rating INTEGER,
                    comment TEXT,
                    quality_score FLOAT,
                    issues TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id),
                    FOREIGN KEY (feedback_by) REFERENCES users(id)
                )
            """))
            conn.execute(text("CREATE INDEX idx_conversation_feedback_conversation_id ON conversation_feedback(conversation_id)"))
            conn.execute(text("CREATE INDEX idx_conversation_feedback_feedback_by ON conversation_feedback(feedback_by)"))
            conn.commit()
            print("Created conversation_feedback table")
        except Exception as e:
            if "already exists" not in str(e):
                print(f"Error creating feedback table: {e}")
            conn.rollback()

def down(engine):
    """Rollback migration"""
    from sqlalchemy import text
    
    with engine.connect() as conn:
        try:
            conn.execute(text("DROP TABLE IF EXISTS conversation_feedback"))
            conn.commit()
            print("Dropped conversation_feedback table")
        except Exception as e:
            print(f"Error dropping feedback table: {e}")
            conn.rollback()
