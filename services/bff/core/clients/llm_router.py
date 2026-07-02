from core.config import settings
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from .base import BaseServiceClient

# --- Models ---

class ChatRequest(BaseModel):
    prompt: str
    context: Optional[str] = ""
    session_id: Optional[str] = "default"
    providers: Optional[List[str]] = ["ollama", "groq"]
    history: Optional[List[dict]] = []
    system_prompt: Optional[str] = None
    provider: Optional[str] = None
    model_name: Optional[str] = None
    tenant_id: Optional[str] = None
    bot_id: Optional[int] = None
    use_tools: Optional[bool] = False
    is_voice: Optional[bool] = False
    voice_max_sentences: Optional[int] = 3
    bot_category: Optional[str] = "general"
    vertical: Optional[str] = "general"
    is_ephemeral: Optional[bool] = False
    user_role: Optional[str] = "user"
    mfa_token: Optional[str] = None

class SentimentRequest(BaseModel):
    transcript: str
    provider: Optional[str] = None
    model_name: Optional[str] = None
    api_key: Optional[str] = None

class TopicRequest(BaseModel):
    transcripts: List[str]
    provider: Optional[str] = None
    model_name: Optional[str] = None
    api_key: Optional[str] = None

class TranslateRequest(BaseModel):
    text: str
    target_lang: str
    provider: Optional[str] = None
    model_name: Optional[str] = None
    tenant_id: Optional[str] = None
    bot_id: Optional[int] = None

class EvaluationRequest(BaseModel):
    query: str
    answer: str
    context: str
    provider: Optional[str] = None
    model_name: Optional[str] = None
    api_key: Optional[str] = None

# --- Client ---

class LLMRouterClient(BaseServiceClient):
    def __init__(self):
        super().__init__(settings.LLM_ROUTER_URL, settings.LLM_ROUTER_API_KEY, "LLMRouter")

    async def rag_llm(self, req: ChatRequest, trace_id: Optional[str] = None) -> Dict[str, Any]:
        headers = {"X-Trace-ID": trace_id} if trace_id else None
        return await self.post("/api/rag_llm", json_data=req.model_dump(), headers=headers)

    def rag_llm_stream(self, req: ChatRequest, trace_id: Optional[str] = None):
        headers = {"X-Trace-ID": trace_id} if trace_id else None
        return self.stream("POST", "/api/rag_llm_stream", json_data=req.model_dump(), headers=headers)

    async def analyze_sentiment(self, req: SentimentRequest) -> Dict[str, Any]:
        return await self.post("/api/analyze/sentiment", json_data=req.model_dump())

    async def analyze_topics(self, req: TopicRequest) -> Dict[str, Any]:
        return await self.post("/api/analyze/topics", json_data=req.model_dump())

    async def analyze_evaluation(self, req: EvaluationRequest) -> Dict[str, Any]:
        return await self.post("/api/analyze/evaluation", json_data=req.model_dump())

    async def translate(self, req: TranslateRequest, trace_id: str) -> str:
        """High-speed translation using LLM Router."""
        prompt = f"Translate the following text to {req.target_lang}. Return ONLY the translated text, no explanation.\n\nText: {req.text}"
        chat_req = ChatRequest(
            prompt=prompt,
            system_prompt="You are a professional translator. Return only the translated text.",
            provider=req.provider or "groq",
            model_name=req.model_name or "llama-3.3-70b-versatile",
            tenant_id=req.tenant_id,
        )
        # Add bot_id to the request dict manually since ChatRequest doesn't have it explicitly in this version
        # but the router expects it for invariants
        payload = chat_req.model_dump()
        payload["bot_id"] = req.bot_id
        
        resp = await self.post("/api/rag_llm", json_data=payload, headers={"X-Trace-ID": trace_id})
        return resp.get("answer", req.text) if resp else req.text

# Global Instance
llm_router_client = LLMRouterClient()
