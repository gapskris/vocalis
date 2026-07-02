from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Numeric, Text, JSON, Float, UniqueConstraint, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class Tenant(Base):
    __tablename__ = "tenants"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    global_system_prompt = Column(Text, nullable=True)  # Global prompt for all bots in this tenant
    daily_limit = Column(Float, default=100.0) # Daily spend limit in USD
    human_cost_per_query = Column(Float, default=5.25) # Advanced Analytics ROI
    token_roi_multiplier = Column(Float, default=0.002) # Cache savings ROI
    is_stealth = Column(Boolean, default=True) # Stealth Mode Plus: Hides technical/infra details from Tenant Admins
    region = Column(String(50), default="global") # Enterprise Phase: Data Residency & Geo-Pinning
    dashboard_api_key = Column(String(512), nullable=True) # Dedicated API key for dashboard background metrics
    rate_limit_rpm = Column(Integer, default=60) # Elite: Per-tenant RPM quota
    sso_enabled = Column(Boolean, default=False) # Pillar 1: Enterprise SSO Toggle
    data_retention_days = Column(Integer, default=90) # Module 9: GDPR Retention (Days)
    created_at = Column(DateTime, default=datetime.utcnow)
    users = relationship("User", back_populates="tenant")
    bots = relationship("Bot", back_populates="tenant")
    api_keys = relationship("ApiKey", back_populates="tenant", cascade="all, delete-orphan")
    usage_records = relationship("UsageRecord", back_populates="tenant", cascade="all, delete-orphan")
    sso_config = relationship("TenantSSOConfig", back_populates="tenant", uselist=False, cascade="all, delete-orphan")

class TenantSSOConfig(Base):
    """Institutional-Elite: Advanced IAM (Pillar 1).
    Stores OIDC / SAML metadata for enterprise identity federation.
    """
    __tablename__ = "tenant_sso_configs"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), unique=True, nullable=False)
    provider_type = Column(String, default="oidc") # 'oidc' or 'saml'
    client_id = Column(String, nullable=True)
    client_secret_encrypted = Column(String, nullable=True) # Encrypted at rest
    discovery_url = Column(String, nullable=True) 
    issuer_url = Column(String, nullable=True)
    jwks_uri = Column(String, nullable=True)
    
    tenant = relationship("Tenant", back_populates="sso_config")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    department = Column(String, nullable=True) # Priya Goal #1: Department-level RBAC
    role = Column(String, default="admin") # Default to admin for now to ensure visibility
    is_active = Column(Boolean, default=True)
    failed_login_attempts = Column(Integer, default=0)
    lockout_until = Column(DateTime, nullable=True)
    pii_scrubbed_at = Column(DateTime, nullable=True) # Module 9: Right to be Forgotten link
    
    # Pillar 1: Identity Federation
    auth_source = Column(String, default="local") # 'local' or 'sso'
    external_id = Column(String, nullable=True) # SCIM / OIDC Subject ID
    
    created_at = Column(DateTime, default=datetime.utcnow)
    tenant = relationship("Tenant", back_populates="users")
    conversations = relationship("Conversation", back_populates="user")
    feedback = relationship("ConversationFeedback", back_populates="submitted_by")
    user_feedback_records = relationship("UserFeedback", back_populates="user")
    bot_permissions = relationship("BotPermission", back_populates="user", cascade="all, delete-orphan")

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

class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token_hash = Column(String, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    is_used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User")

class Bot(Base):
    __tablename__ = "bots"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    tenant_bot_index = Column(Integer, default=1)  # Sequence number within tenant (1, 2, 3...)
    name = Column(String, nullable=False)
    description = Column(Text)
    system_prompt = Column(Text)
    published_prompt_id = Column(Integer, nullable=True)  # Marcus Goal #2: Published version pointer
    provider = Column(String)  # 'openai', 'anthropic', 'groq', 'ollama'
    model_name = Column(String)
    api_key = Column(String, nullable=True)  # Tenant-provided LLM key
    category = Column(String, default="general") # Liability Shield: 'medical', 'finance', etc.
    is_public = Column(Boolean, default=False) # Phase 103: Public Chat Widget flag
    voice_barge_in_enabled = Column(Boolean, default=True) # Module 6: Real-time interruption toggle
    voice_max_sentences = Column(Integer, default=3)  # Module 4: Max spoken sentences per voice response (configurable per-bot)
    tts_provider = Column(String, default="piper") # Module 3: 'piper' or 'xtts'
    tts_voice_id = Column(String, nullable=True) # Specific voice name for Piper or XTTS
    tts_cloning_reference = Column(String, nullable=True) # Path to wav or model ID for cloning
    stt_vad_threshold = Column(Float, default=0.5) # Module 2: VAD sensitivity (0.0 to 1.0)
    stt_vad_min_speech_ms = Column(Integer, default=250) # Module 2: Min duration to consider as speech
    allowed_origins = Column(JSON, nullable=True) # e.g. ["https://example.com"]
    
    # V2 Institutional Fields
    v2_mode = Column(Boolean, default=False)
    vertical = Column(String, default="general")
    is_local_only = Column(Boolean, default=False)
    
    # A/B Testing Fields
    ab_test_enabled = Column(Boolean, default=False)
    variant_a_id = Column(Integer, ForeignKey("bot_prompt_versions.id"), nullable=True)
    variant_b_id = Column(Integer, ForeignKey("bot_prompt_versions.id"), nullable=True)
    variant_split = Column(Float, default=0.5) # % traffic to Variant A (0.0 to 1.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    last_activity = Column(DateTime, default=datetime.utcnow)
    
    # Requirements: Each bot requires a unique name within tenant (FR-BOT-002)
    __table_args__ = (UniqueConstraint('tenant_id', 'name', name='_tenant_bot_name_uc'),)

    tenant = relationship("Tenant", back_populates="bots")
    conversations = relationship("Conversation", back_populates="bot", cascade="all, delete-orphan", foreign_keys="[Conversation.bot_id]")
    data_sources = relationship("DataSource", back_populates="bot", cascade="all, delete-orphan")
    connectors = relationship("KnowledgeConnector", back_populates="bot", cascade="all, delete-orphan")
    prompt_versions = relationship("BotPromptVersion", back_populates="bot", cascade="all, delete-orphan", foreign_keys="[BotPromptVersion.bot_id]")
    permissions = relationship("BotPermission", back_populates="bot", cascade="all, delete-orphan")
    usage_records = relationship("UsageRecord", back_populates="bot")

class DataSource(Base):
    __tablename__ = "data_sources"
    id = Column(Integer, primary_key=True)
    bot_id = Column(Integer, ForeignKey("bots.id"), nullable=False)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    source_type = Column(String, nullable=False)  # 'file' or 'url'
    source_name = Column(String, nullable=False)  # filename or URL
    source_path = Column(Text, nullable=True)  # file path if applicable
    status = Column(String, default="pending")  # 'pending', 'completed', 'failed'
    task_id = Column(String, nullable=True) # Celery task tracking ID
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
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True) # Nullable for public widget anonymous users
    bot_id = Column(Integer, ForeignKey("bots.id"), nullable=False, index=True)
    session_id = Column(String, nullable=True, index=True) # Anonymous widget visitor UUID (set by browser localStorage)
    title = Column(String, nullable=True)  # Optional title for the conversation
    sentiment = Column(String, nullable=True) # Sarah Chen Goal #2: 'Satisfied', 'Neutral', 'Frustrated'
    sentiment_retry_count = Column(Integer, default=0) # Phase 48: Background Job Resilience
    prompt_version_id = Column(Integer, ForeignKey("bot_prompt_versions.id"), nullable=True) # A/B testing attribution
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user = relationship("User", back_populates="conversations")
    bot = relationship("Bot", back_populates="conversations", foreign_keys=[bot_id])
    prompt_version = relationship("BotPromptVersion", foreign_keys=[prompt_version_id])
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    user_feedback = relationship("UserFeedback", back_populates="conversation", uselist=False, cascade="all, delete-orphan")
    feedback_records = relationship("ConversationFeedback", back_populates="conversation", uselist=False, cascade="all, delete-orphan")
    tool_approvals = relationship("ToolApproval", back_populates="conversation", cascade="all, delete-orphan")

class TenantTrend(Base):
    """Sarah Chen Goal #4: Topic Trend Summarization & Gap Analysis"""
    __tablename__ = "tenant_trends"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    date = Column(String, nullable=False) # YYYY-MM-DD
    summary = Column(Text, nullable=False)
    top_issues = Column(JSON, nullable=True) # list of strings
    gap_analysis = Column(Text, nullable=True) # Recommendations for missing docs
    source_conversation_ids = Column(JSON, nullable=True) # IDs used for this clustering
    created_at = Column(DateTime, default=datetime.utcnow)
    tenant = relationship("Tenant")

class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False, index=True)
    role = Column(String, nullable=False, index=True)  # 'user' or 'bot'
    content = Column(Text, nullable=False)
    rag_confidence = Column(Float, nullable=True)  # Confidence score from RAG retrieval
    data_source = Column(String, nullable=True)  # 'Knowledge Base' or 'AI Knowledge'
    ttft_ms = Column(Float, nullable=True)  # Time-to-first-token in milliseconds (TTFT KPI)
    token_count = Column(Integer, nullable=True)
    cost = Column(Numeric(10, 6), nullable=True)
    
    # Enterprise Phase: RAGAS-Lite & Automated Evaluation
    groundedness_score = Column(Float, nullable=True) # Score 0-1.0 (Judge LLM)
    relevance_score = Column(Float, nullable=True) # Score 0-1.0 (Judge LLM)
    
    # HTI-1 Rule: AI Transparency Metadata
    model_version = Column(String(100), nullable=True) 
    model_provider = Column(String(50), nullable=True)
    
    audit_id = Column(Integer, ForeignKey("audit_ledger.id"), nullable=True) # Traceability Link
    
    created_at = Column(DateTime, default=datetime.utcnow)
    conversation = relationship("Conversation", back_populates="messages")
    audit_record = relationship("AuditLedger", foreign_keys=[audit_id])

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

class UsageRecord(Base):
    """Tracks daily financial spend per tenant for quota enforcement"""
    __tablename__ = "usage_records"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    bot_id = Column(Integer, ForeignKey("bots.id"), nullable=True) # Priya Goal #2: Bot-level attribution
    date = Column(String, nullable=False)  # Format: YYYY-MM-DD
    amount = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tenant = relationship("Tenant", back_populates="usage_records")
    bot = relationship("Bot", back_populates="usage_records")

class TaskOutbox(Base):
    """Institutional-Elite: Asynchronous Action Bus (Pillar 4)
    Stores emitted tool calls for external enterprise systems to consume.
    """
    __tablename__ = "task_outbox"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    thread_id = Column(String, nullable=False) # LangGraph Thread ID
    tool_name = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    status = Column(String, default="emitted") # 'emitted', 'completed', 'failed'
    result = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

class BotPromptVersion(Base):
    """Marcus Rodriguez Goal #2: Sandbox vs Production & Prompt Versioning"""
    __tablename__ = "bot_prompt_versions"
    id = Column(Integer, primary_key=True)
    bot_id = Column(Integer, ForeignKey("bots.id"), nullable=False)
    prompt_text = Column(Text, nullable=False)
    version_label = Column(String, nullable=True) # e.g. "v1", "Release candidate"
    is_published = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    bot = relationship("Bot", back_populates="prompt_versions", foreign_keys=[bot_id])

class BotPermission(Base):
    """Priya Patel Goal #1: Granular RBAC (Bot-level permissions)"""
    __tablename__ = "bot_permissions"
    id = Column(Integer, primary_key=True)
    bot_id = Column(Integer, ForeignKey("bots.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role = Column(String, nullable=False) # 'owner', 'editor', 'viewer'
    created_at = Column(DateTime, default=datetime.utcnow)
    
    bot = relationship("Bot", back_populates="permissions")
    user = relationship("User", back_populates="bot_permissions")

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
    
    # Pillar 4: Granular Scoping
    allowed_bot_ids = Column(JSON, nullable=True) # List of integer IDs
    scopes = Column(JSON, nullable=True) # List of strings e.g. ["chat:interact", "audit:view"]
    
    tenant = relationship("Tenant", back_populates="api_keys")

class SystemAudit(Base):
    __tablename__ = "system_audit_logs"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True) 
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False) 
    action = Column(String, nullable=False) 
    resource_type = Column(String, nullable=False) 
    resource_id = Column(String, nullable=True)
    audit_metadata = Column(JSON, nullable=True) 
    ip_address = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant", foreign_keys=[tenant_id])
    user = relationship("User", foreign_keys=[user_id])

class AuditLedger(Base):
    """
    Phase 100: Immutable, cryptographically-chained audit ledger.
    Each record contains a SHA-256 hash that includes the hash of the PREVIOUS record.
    This creates a 'Tamper-Evident' chain for legal and compliance defensibility.
    """
    __tablename__ = "audit_ledger"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=True) # None for SYSTEM
    action = Column(String, nullable=False, index=True) # e.g., 'RAG_RETRIEVAL', 'PROMPT_UPDATE'
    resource_type = Column(String, nullable=True) # e.g., 'bot', 'datasource', 'tenant_settings'
    resource_id = Column(String, nullable=True)
    metadata_json = Column(JSON, nullable=True) # Full context/diff/payload
    
    # HTI-1 Rule: Model lineage for AI decisions
    model_metadata = Column(JSON, nullable=True) # e.g. {"model": "gpt-4o", "version": "2024-05-13"}
    
    # Cryptographic Chain Fields
    previous_hash = Column(String, nullable=True) # Linked to last record's current_hash
    current_hash = Column(String, nullable=False, index=True) # SHA256(metadata + previous_hash)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    tenant = relationship("Tenant")
    user = relationship("User")

class ToolApproval(Base):
    """
    Phase 4: Shadow Mode (Human-In-The-Loop).
    Stores sensitive tool execution requests that require manual authorization.
    """
    __tablename__ = "tool_approvals"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    bot_id = Column(Integer, ForeignKey("bots.id"), nullable=False)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    
    tool_name = Column(String, nullable=False) # e.g., 'send_email', 'update_crm'
    tool_input = Column(JSON, nullable=False) # JSON payload the AI is trying to send
    
    status = Column(String, default="pending") # 'pending', 'approved', 'rejected'
    approver_id = Column(Integer, ForeignKey("users.id"), nullable=True) # Admin who resolved it
    
    # State tracking for resumption
    checkpoint_id = Column(String, nullable=True) # Linked to LangGraph state checkpoint
    
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    
    # Relationships
    tenant = relationship("Tenant")
    bot = relationship("Bot")
    conversation = relationship("Conversation")
    approver = relationship("User")
