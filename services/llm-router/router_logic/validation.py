from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
import re

# ============================================================================
# RESOURCE LIMITS (Security & Performance)
# ============================================================================

MAX_INPUT_LENGTH = 4000  # characters
MAX_OUTPUT_LENGTH = 2000  # characters (enforced in main.py)
MAX_CONTEXT_LENGTH = 8000  # characters
MAX_HISTORY_MESSAGES = 50  # messages per session

class ChatRequest(BaseModel):
    """Validated request model for chat endpoints"""
    prompt: str = Field(..., min_length=1, max_length=MAX_INPUT_LENGTH)
    context: Optional[str] = Field(default="", max_length=MAX_CONTEXT_LENGTH)
    session_id: Optional[str] = Field(default="default", max_length=100)
    providers: Optional[List[str]] = Field(default=["ollama", "groq"])
    history: Optional[List[dict]] = Field(default=[])
    system_prompt: Optional[str] = Field(None, max_length=2000)
    provider: Optional[str] = None
    model_name: Optional[str] = None
    api_key: Optional[str] = None
    use_tools: Optional[bool] = False
    bot_category: Optional[str] = "general" # Liability Shield
    tenant_id: Optional[str] = None  # Phase 24: Tenant isolation for cache scoping
    bot_id: Optional[int] = None    # Phase 16: For RAG tool targeting
    is_voice: Optional[bool] = False  # Module 4: Voice channel flag - triggers phonetic filter
    voice_max_sentences: Optional[int] = 3  # Module 4: Per-bot sentence cap for spoken responses
    is_ephemeral: Optional[bool] = False  # Legal Phase: Zero-Persistence Mode (Incognito)
    user_role: Optional[str] = "user"     # Legal Phase: Privilege Shield Role
    mfa_token: Optional[str] = None       # Financial Phase: Transaction MFA
    vertical: Optional[str] = "general"   # Institutional Vertical (Healthcare, Legal, Finance, General)
    
    @field_validator('prompt')
    @classmethod
    def validate_prompt(cls, v: str) -> str:
        """Ensure prompt is not just whitespace"""
        if not v.strip():
            raise ValueError('Prompt cannot be empty or whitespace only')
        return v.strip()
    
    @field_validator('session_id')
    @classmethod
    def validate_session_id(cls, v: str) -> str:
        """Sanitize session_id to prevent injection attacks"""
        # Allow alphanumeric, underscore, hyphen only
        if not re.match(r'^[a-zA-Z0-9_-]+$', v):
            raise ValueError('session_id must contain only alphanumeric characters, underscores, and hyphens')
        return v
    
    @field_validator('providers')
    @classmethod
    def validate_providers(cls, v: List[str]) -> List[str]:
        """Ensure providers list is valid"""
        valid_providers = {"gpt", "claude", "mistral", "openai", "anthropic", "ollama", "groq", "llama3"}
        if not v:
            return ["ollama", "groq"]
        # Filter to only valid providers
        filtered = [p for p in v if p in valid_providers]
        if not filtered:
            return ["ollama", "groq"]
        return filtered[:3]  # Limit to 3 providers max

class StreamRequest(BaseModel):
    """Validated request model for streaming endpoints"""
    prompt: str = Field(..., min_length=1, max_length=MAX_INPUT_LENGTH)
    context: Optional[str] = Field(default="", max_length=MAX_CONTEXT_LENGTH)
    session_id: Optional[str] = Field(default="default", max_length=100)
    providers: Optional[List[str]] = Field(default=["ollama", "groq"])
    history: Optional[List[dict]] = Field(default=[])
    system_prompt: Optional[str] = Field(None, max_length=2000)
    provider: Optional[str] = None
    model_name: Optional[str] = None
    api_key: Optional[str] = None
    use_tools: Optional[bool] = False
    bot_category: Optional[str] = "general" # Liability Shield
    tenant_id: Optional[str] = None  # Phase 24: Tenant isolation for cache scoping
    bot_id: Optional[int] = None    # Phase 16: For RAG tool targeting
    is_voice: Optional[bool] = False  # Module 4: Voice channel flag
    voice_max_sentences: Optional[int] = 3  # Module 4: Per-bot sentence cap
    is_ephemeral: Optional[bool] = False  # Legal Phase: Zero-Persistence Mode (Incognito)
    user_role: Optional[str] = "user"     # Legal Phase: Privilege Shield Role
    vertical: Optional[str] = "general"   # Institutional Vertical
    
    @field_validator('prompt')
    @classmethod
    def validate_prompt(cls, v: str) -> str:
        if not v.strip():
            raise ValueError('Prompt cannot be empty')
        return v.strip()
    
    @field_validator('session_id')
    @classmethod
    def validate_session_id(cls, v: str) -> str:
        if not re.match(r'^[a-zA-Z0-9_-]+$', v):
            raise ValueError('Invalid session_id format')
        return v
    
    @field_validator('providers')
    @classmethod
    def validate_providers(cls, v: List[str]) -> List[str]:
        valid_providers = {"gpt", "claude", "mistral", "openai", "anthropic", "ollama", "groq", "llama3"}
        if not v:
            return ["ollama", "groq"]
        filtered = [p for p in v if p in valid_providers]
        return filtered[:3] if filtered else ["ollama", "groq"]

class SentimentRequest(BaseModel):
    """Request model for sentiment analysis"""
    transcript: str = Field(..., min_length=1)
    provider: Optional[str] = None
    model_name: Optional[str] = None
    api_key: Optional[str] = None

class TopicRequest(BaseModel):
    """Request model for topic/gap analysis"""
    transcripts: List[str] = Field(..., min_items=1)
    provider: Optional[str] = None
    model_name: Optional[str] = None
    api_key: Optional[str] = None
