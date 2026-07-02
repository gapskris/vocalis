from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Numeric, Text, JSON, Float, UniqueConstraint
from sqlalchemy.orm import relationship, backref
from datetime import datetime
from database import Base

class Tenant(Base):
    __tablename__ = "tenants"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    global_system_prompt = Column(Text, nullable=True)  # Global prompt for all bots in this tenant
    created_at = Column(DateTime, default=datetime.utcnow)
    users = relationship("User", back_populates="tenant")
    bots = relationship("Bot", back_populates="tenant")
    api_keys = relationship("ApiKey", back_populates="tenant", cascade="all, delete-orphan")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    name = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="user")  # 'user', 'admin', 'super_admin'
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    tenant = relationship("Tenant", back_populates="users")
    conversations = relationship("Conversation", back_populates="user")
    feedback = relationship("ConversationFeedback", back_populates="submitted_by")
    user_feedback_records = relationship("UserFeedback", back_populates="user")

class UserFeedback(Base):
    """Feedback from tenant users about their chat experience"""
    __tablename__ = "user_feedback"
    id = Column(Integer, primary_key=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    rating = Column(Integer, nullable=False)  # 1-5 stars
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    conversation = relationship("Conversation", back_populates="user_feedback")
    user = relationship("User", back_populates="user_feedback_records")

class Bot(Base):
    __tablename__ = "bots"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    tenant_bot_index = Column(Integer, default=1)  # Sequence number within tenant (1, 2, 3...)
    name = Column(String, nullable=False)
    description = Column(Text)
    system_prompt = Column(Text)
    provider = Column(String)  # 'openai', 'anthropic', 'groq', 'ollama'
    model_name = Column(String)
    api_key = Column(String, nullable=True)  # Tenant-provided LLM key
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Requirements: Each bot requires a unique name within tenant (FR-BOT-002)
    __table_args__ = (UniqueConstraint('tenant_id', 'name', name='_tenant_bot_name_uc'),)

    tenant = relationship("Tenant", back_populates="bots")
    conversations = relationship("Conversation", back_populates="bot", cascade="all, delete-orphan")
    data_sources = relationship("DataSource", back_populates="bot", cascade="all, delete-orphan")
    connectors = relationship("KnowledgeConnector", back_populates="bot", cascade="all, delete-orphan")

class DataSource(Base):
    __tablename__ = "data_sources"
    id = Column(Integer, primary_key=True)
    bot_id = Column(Integer, ForeignKey("bots.id"), nullable=False)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    source_type = Column(String, nullable=False)  # 'file' or 'url'
    source_name = Column(String, nullable=False)  # filename or URL
    source_path = Column(Text, nullable=True)  # file path if applicable
    status = Column(String, default="pending")  # 'pending', 'completed', 'failed'
    error_message = Column(Text, nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    bot = relationship("Bot", back_populates="data_sources")

class KnowledgeConnector(Base):
    __tablename__ = "knowledge_connectors"
    id = Column(Integer, primary_key=True)
    bot_id = Column(Integer, ForeignKey("bots.id"), nullable=False)
    connector_type = Column(String, nullable=False) # 'website', 'drive', 'notion'
    source_config = Column(JSON, nullable=False) # Stores url, credentials, etc.
    last_sync_at = Column(DateTime, nullable=True)
    last_sync_status = Column(String, default="pending") # 'success', 'failed', 'pending'
    last_content_hash = Column(String, nullable=True) # MD5 hash of extracted text
    created_at = Column(DateTime, default=datetime.utcnow)

    bot = relationship("Bot", back_populates="connectors")

class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    bot_id = Column(Integer, ForeignKey("bots.id"), nullable=False)
    title = Column(String, nullable=True)  # Optional title for the conversation
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user = relationship("User", back_populates="conversations")
    bot = relationship("Bot", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    user_feedback = relationship("UserFeedback", back_populates="conversation", uselist=False)
    feedback_records = relationship("ConversationFeedback", back_populates="conversation", uselist=False)

class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    role = Column(String, nullable=False)  # 'user' or 'bot'
    content = Column(Text, nullable=False)
    rag_confidence = Column(Float, nullable=True)  # Confidence score from RAG retrieval
    created_at = Column(DateTime, default=datetime.utcnow)
    conversation = relationship("Conversation", back_populates="messages")

class Credit(Base):
    __tablename__ = "credits"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Usage(Base):
    __tablename__ = "usage"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    credits_used = Column(Numeric(10, 2), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class ConversationFeedback(Base):
    """Super admin feedback on conversation quality"""
    __tablename__ = "conversation_feedback"
    id = Column(Integer, primary_key=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    feedback_by = Column(Integer, ForeignKey("users.id"), nullable=False)  # Super admin who gave feedback
    rating = Column(Integer, nullable=False)  # 1-5 stars
    comment = Column(Text, nullable=True)  # Optional detailed feedback
    quality_score = Column(Float, nullable=True)  # 0-1.0 normalized score
    issues = Column(JSON, nullable=True)  # List of issues: ["hallucination", "irrelevant", "incomplete"]
    created_at = Column(DateTime, default=datetime.utcnow)
    conversation = relationship("Conversation", back_populates="feedback_records")
    submitted_by = relationship("User", back_populates="feedback")

class ApiKey(Base):
    __tablename__ = "api_keys"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    name = Column(String, nullable=False)
    key_prefix = Column(String, nullable=False)  # tc_...
    key_hash = Column(String, nullable=False)  # Hashed key for verification
    status = Column(String, default="active")  # 'active', 'revoked'
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used_at = Column(DateTime, nullable=True)
    

class SystemAudit(Base):
    __tablename__ = "system_audit_logs"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=True)
    tenant_id = Column(Integer, nullable=False)
    action = Column(String, nullable=False)
    resource_type = Column(String, nullable=False)
    resource_id = Column(String, nullable=True)
    audit_metadata = Column(JSON, nullable=True)
    ip_address = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

