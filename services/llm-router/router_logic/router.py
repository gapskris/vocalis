import os
from loguru import logger
from typing import Optional

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from langchain_anthropic import ChatAnthropic
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.messages import HumanMessage

from .memory import get_session_history, get_session_facts
from .tools import AVAILABLE_TOOLS
from .circuit import registry as circuit_registry

try:
    from langchain_mistralai import ChatMistralAI
    MISTRAL_AVAILABLE = True
except ImportError:
    MISTRAL_AVAILABLE = False

try:
    from langgraph.prebuilt import create_react_agent
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False
    logger.warning("LangGraph not available - tool execution will be limited")

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from .evaluation import JudgeEvaluator
from .guardrails.pii import PIIAnonymizer

from .config import settings

# Phase 3: Centralized Model Configuration & Pricing
DEFAULT_MODELS = {
    "openai": settings.OPENAI_MODEL,
    "anthropic": settings.ANTHROPIC_MODEL,
    "ollama": settings.OLLAMA_MODEL,
    "mistral": settings.MISTRAL_MODEL,
    "groq": settings.GROQ_MODEL,
    "translation": settings.TRANSLATION_MODEL,
    "sentiment": settings.SENTIMENT_MODEL,
    "detection": settings.DETECTION_MODEL
}

# Enterprise Phase: Shadow Mode (HITL) Sensitive Tools
SENSITIVE_TOOLS = [
    "send_email", "update_crm", "db_write", "executor_tool", 
    "process_stripe_refund", "create_support_ticket", "book_hubspot_meeting"
]

SYSTEM_DEFAULT_PROVIDER = settings.SYSTEM_DEFAULT_PROVIDER
# Resilient fallback chain for background tasks (Analytics, Translation)
SYSTEM_FALLBACK_CHAIN = ["groq", "mistral", "openai", "anthropic", "ollama"]

# Pricing table (Price per 1M tokens in USD)
# Blended rates for simple estimation
PRICES = {
    "gpt-4o": 10.0,
    "gpt-4o-mini": 0.30,
    "claude-3-5-sonnet-20241022": 9.0,
    "claude-3-haiku-20240307": 0.50,
    "llama-3.3-70b-versatile": 0.70,
    "llama-3.1-8b-instant": 0.05,
    "llama3.2": 0.0,
    "nomic-embed-text": 0.0,
    "dev-model": 0.0
}

# LLM provider initialization with robustness (NFR-COST-006: Hard Token Budgets)
# Resolve API Key & Log Config Source
def log_config(provider: str, model: str, m_src: str, key: str, k_src: str):
    masked_key = f"{key[:6]}...{key[-4:]}" if key and len(key) > 10 else ("***" if key else "None")
    logger.info("[Configuration] Provider: {} | Model: {} [Source: {}] | API Key: {} [Source: {}]", 
                provider, model, m_src, masked_key, k_src)

def get_llm(provider_name: Optional[str] = None, model_name: Optional[str] = None, api_key: Optional[str] = None, max_tokens: int = 512, temperature: float = 0.7):
    """Lazily initialize and return the requested LLM provider with strict token limits."""
    # Phase 35: System-wide default provider
    provider_name = provider_name or settings.SYSTEM_DEFAULT_PROVIDER
    
    # Phase 3/35: Normalize Inference Parameters & Strict Model Enforcement
    top_p = 0.9 
    
    # Phase 24: Enterprise Credential Enforcement
    if settings.FORCE_API_KEY and not api_key:
        if provider_name not in ["ollama"]: # Ollama often doesn't need a key
             logger.error(f"[Credential Check] Mandatory API key missing for provider: {provider_name}")
             raise ValueError(f"API Key mandatory in bot settings for {provider_name}. Please provide your own key in the Bot Edit screen.")

    # Resolve Model Name (Bot -> Env -> Error)
    model_source = "Bot" if model_name else "Environment"
    resolved_model = model_name or DEFAULT_MODELS.get(provider_name)
    if not resolved_model and provider_name in ["openai", "gpt", "anthropic", "claude", "mistral", "ollama", "groq", "llama3"]:
        raise ValueError(f"No model name provided for {provider_name}. Please specify in bot settings or set {provider_name.upper()}_MODEL in config")

    try:
        if provider_name in ["gpt", "openai"]:
            key_source = "Bot" if api_key else "Environment"
            key = api_key or settings.OPENAI_API_KEY
            if not key:
                raise ValueError(f"OpenAI API Key not found in bot settings or config")
            
            log_config("openai", resolved_model, model_source, key, key_source)
            return ChatOpenAI(
                model=resolved_model, 
                openai_api_key=key, 
                temperature=temperature,
                max_tokens=max_tokens,
                top_p=top_p
            )
        
        if provider_name in ["claude", "anthropic"]:
            key_source = "Bot" if api_key else "Environment"
            key = api_key or settings.ANTHROPIC_API_KEY
            if not key:
                raise ValueError(f"Anthropic API Key not found in bot settings or config")
            
            log_config("anthropic", resolved_model, model_source, key, key_source)
            return ChatAnthropic(
                model=resolved_model, 
                anthropic_api_key=key, 
                temperature=temperature,
                max_tokens=max_tokens,
                top_p=top_p
            )
        
        if provider_name == "mistral":
            key_source = "Bot" if api_key else "Environment"
            key = api_key or settings.MISTRAL_API_KEY
            if not key:
                raise ValueError(f"Mistral API Key not found in bot settings or config")
            
            log_config("mistral", resolved_model, model_source, key, key_source)
            
            # Re-check availability at runtime
            try:
                return ChatMistralAI(
                    model=resolved_model,
                    api_key=key,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    top_p=top_p
                )
            except ImportError:
                logger.warning("langchain-mistralai not installed, falling back to OpenAI wrapper")
                return ChatOpenAI(
                    model=resolved_model,
                    api_key=key,
                    base_url="https://api.mistral.ai/v1",
                    temperature=temperature,
                    max_tokens=max_tokens
                )

        if provider_name == "ollama":
            # Phase 30: Cloud/Local Switching Logic
            key_source = "Bot" if api_key else "Environment"
            key = api_key or os.getenv("OLLAMA_API_KEY")
            
            if not key:
                raise ValueError(f"Ollama API Key not found in bot settings or config. For local-only access, set 'local' as the key.")

            client_kwargs = None
            if key.lower() == "local":
                # Regular Local Ollama: use the standard URL
                base_url = settings.OLLAMA_URL
            else:
                # Cloud Ollama: use OLLAMA_CLOUD_URL or default to ollama.com official cloud
                base_url = settings.OLLAMA_CLOUD_URL
                if not base_url or ("127.0.0.1" in base_url or "localhost" in base_url):
                    base_url = "https://ollama.com"
                # Official Ollama authentication requires Auth header
                client_kwargs = {"headers": {"Authorization": f"Bearer {key}"}}

            log_config("ollama", resolved_model, model_source, key, key_source)
            return ChatOllama(
                model=resolved_model,
                base_url=base_url,
                temperature=temperature,
                num_predict=max_tokens, # Map max_tokens to Ollama's num_predict (NFR-COST-006)
                client_kwargs=client_kwargs
            )
            
        if provider_name in ["groq", "llama3"]:
            key_source = "Bot" if api_key else "Environment"
            key = api_key or settings.GROQ_API_KEY
            if not key:
                raise ValueError(f"Groq API Key not found in bot settings or config")
            
            log_config("groq", resolved_model, model_source, key, key_source)
            return ChatGroq(
                model=resolved_model, 
                groq_api_key=key, 
                temperature=temperature,
                max_tokens=max_tokens,
                model_kwargs={"top_p": top_p},
                timeout=10.0
            )
            
    except ValueError as ve:
        # Re-raise credential errors so they bubble up to the API/BFF
        raise ve
    except Exception as e:
        logger.error(f"Failed to initialize provider {provider_name}: {e}")
    return None

def get_llm_with_tools(provider_name: str, model_name: Optional[str] = None, api_key: Optional[str] = None, max_tokens: int = 512):
    """Returns an LLM instance bound with available agentic tools."""
    llm = get_llm(provider_name, model_name, api_key, max_tokens)
    if not llm: return None
    
    # Check if provider supports tool calling (OpenAI, Groq, Anthropic do)
    if provider_name in ["gpt", "openai", "groq", "llama3", "claude", "anthropic"]:
        try:
            return llm.bind_tools(AVAILABLE_TOOLS)
        except Exception as e:
            logger.warning(f"Tool binding failed for {provider_name}: {e}")
    return llm

# Export provider map (now stores factory functions or just names)
LLM_PROVIDERS_KEYS = ["gpt", "claude", "mistral", "groq", "openai", "anthropic", "ollama", "llama3"]

async def get_system_llm_with_fallback(max_tokens: int = 512, temperature: float = 0.7):
    """
    NFR-REL-004: Get a resilient LLM by trying the fallback chain.
    Used for background tasks like Sentiment, Topics, and Translation.
    """
    
    for provider in SYSTEM_FALLBACK_CHAIN:
        # Phase 47: Circuit Breaker Check
        circuit = circuit_registry.get_circuit(provider)
        if not circuit.can_try():
            logger.debug(f"System fallback: skipping provider {provider} (Circuit OPEN)")
            continue

        try:
            llm = get_llm(provider, max_tokens=max_tokens, temperature=temperature)
            if llm:
                # Test the LLM with a simple check if possible, or just return it
                logger.info(f"System LLM fallback resolved to: {provider}")
                return llm, provider
        except Exception as e:
            logger.warning(f"System fallback: provider {provider} failed to init: {e}")
            circuit.report_failure() # Initialization failure also counts
            continue
            
    logger.error("SYSTEM CRITICAL: All LLM providers in fallback chain failed!")
    return None, None

async def invoke_with_fallback(
    prompt_or_messages,
    provider_name: Optional[str] = None,
    max_tokens: int = 512,
    temperature: float = 0.7,
    fallback_chain: Optional[list[str]] = None,
    trace_id: str = "internal_fallback"
):
    """
    NFR-REL-004: Resiliently invoke an LLM using a sequenced fallback chain.
    Used for analytical tasks where reliability is prioritized over specific provider features.
    """
    chain_to_try = fallback_chain or get_fallback_candidates(provider_name)
    
    last_error = None
    for provider in chain_to_try:
        circuit = circuit_registry.get_circuit(provider)
        if not circuit.can_try():
            logger.debug(f"Invoke fallback: skipping {provider} (Circuit OPEN)")
            continue
            
        try:
            llm = get_llm(provider, max_tokens=max_tokens, temperature=temperature)
            if not llm:
                continue
                
            # Normalize input
            messages = prompt_or_messages
            if isinstance(prompt_or_messages, str):
                messages = [HumanMessage(content=prompt_or_messages)]
            
            logger.info(f"Invoke fallback: Trying provider {provider} | Trace: {trace_id}")
            # Add a strict timeout for background tasks
            response = await llm.ainvoke(
                messages, 
                config={"metadata": {"trace_id": trace_id}, "tags": [trace_id, provider]}
            )
            
            circuit.report_success()
            return response, provider
            
        except Exception as e:
            last_error = e
            logger.warning(f"Invoke fallback: provider {provider} failed: {e}")
            circuit.report_failure()
            continue
            
    raise Exception(f"Analysis failed after trying all providers in chain. Last error: {last_error}")

# NFR-REL-004: LLM Provider Fallback Chain (Legacy helper, keeping for compat)
def get_fallback_candidates(preferred_provider: str = None):
    """
    Get fallback chain of LLM providers.
    """
    if preferred_provider and preferred_provider in LLM_PROVIDERS_KEYS:
        chain = [preferred_provider]
        chain.extend([p for p in SYSTEM_FALLBACK_CHAIN if p != preferred_provider])
        return chain
    return SYSTEM_FALLBACK_CHAIN


async def chat_with_fallback(
    message: str,
    provider_name: Optional[str] = None,
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    system_prompt: Optional[str] = None,
    strict: bool = False  # If True, no fallback is attempted
):
    """
    NFR-REL-004: Chat with automatic provider fallback.
    
    Tries providers in order until one succeeds.
    
    Args:
        message: User message
        provider_name: Preferred provider (optional)
        model_name: Model name (optional)
        system_prompt: System prompt (optional)
        
    Returns:
        LLM response
        
    Raises:
        Exception if all providers fail
    """
    
    # Get fallback chain
    if strict:
        providers = [provider_name or SYSTEM_DEFAULT_PROVIDER]
        logger.info(f"STRICT MODE: Only trying preferred provider: {providers[0]}")
    else:
        providers = get_fallback_candidates(provider_name)
        
    last_error = None
    
    for provider in providers:
        # Phase 47: Circuit Breaker Check
        circuit = circuit_registry.get_circuit(provider)
        if not circuit.can_try():
            logger.warning(f"Circuit OPEN for provider {provider} - skipping")
            continue

        try:
            logger.info(f"Trying provider: {provider}")
            
            # Get LLM for this provider
            llm = get_llm(provider, model_name, api_key=api_key)
            if not llm:
                logger.warning(f"Provider {provider} not available (missing API key)")
                continue
            
            # Create chain
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt or SYSTEM_PROMPT),
                ("user", "{input}")
            ])
            chain = prompt | llm | StrOutputParser()
            
            # Try to invoke with retry
            response = await retry_with_backoff(
                lambda: chain.ainvoke({"input": message, "context": ""}),
                retries=2
            )
            
            logger.info(f"✓ Provider {provider} succeeded")
            circuit.report_success()
            return {
                "response": response,
                "provider": provider,
                "fallback_used": provider != provider_name
            }
            
        except Exception as e:
            last_error = e
            logger.warning(f"Provider {provider} failed: {str(e)}")
            circuit.report_failure()
            continue  # Try next provider
    
    # All providers failed
    logger.error(f"All providers failed. Last error: {last_error}")
    raise Exception(f"All LLM providers failed. Last error: {str(last_error)}")

async def translate_text(text: str, target_lang: str) -> str:
    """
    High-speed translation using Groq.
    Essential for the 'Back-Translation' phase of the Hybrid Voice loop.
    """
    
    if not text.strip():
        return ""
        
    try:
        # Use resilient fallback chain for translation
        llm, provider = await get_system_llm_with_fallback(temperature=0.0)
        
        if not llm:
            logger.warning("No LLM available for translation after fallback")
            return text
            
        prompt = ChatPromptTemplate.from_messages([
            ("system", f"You are a professional translator. Translate the following text to {target_lang}. Return ONLY the translated text."),
            ("user", "{input}")
        ])
        chain = prompt | llm | StrOutputParser()
        
        translated = await chain.ainvoke({"input": text})
        circuit_registry.get_circuit(provider).report_success()
        return translated.strip()
    except Exception as e:
        logger.error(f"Translation failed: {e}")
        try:
            if 'provider' in locals() and provider:
                circuit_registry.get_circuit(provider).report_failure()
        except: pass
        return text


# System prompt template
SYSTEM_PROMPT = """You are a helpful AI assistant. When answering questions:

1. Use information from the BOT-SPECIFIC MEMORY section as the primary source of truth for user details.
2. Use information from the provided context that is relevant to the question. **When you use context, you MUST include citations for EVERY factual claim in the format [Source: Filename] (e.g., "The warranty lasts 2 years [Source: warranty_policy.pdf]").**
3. Utilize the conversation history (provided in the prompt window) to maintain continuity, remember the user's name, and recall previously discussed topics.
4. NEVER claim you don't have memory. You are equipped with a persistent memory system and session history. Acknowledge the user's name and details if they have been shared.
5. If the context contains multiple unrelated topics, focus on what relates to the current question.
6. If the context is minimal or incomplete, provide what information you can and acknowledge limitations, while still leveraging conversation history. **Explicitly state if you are answering from general knowledge when the specific documents do not contain the answer.**
7. DO NOT mix or combine information from different unrelated documents.
8. Be clear, concise, and accurate.
9. Use bullet points for lists and structured information to improve readability.
10. Avoid excessive usage of newlines.
11. **Agentic Capabilities**: You have access to tools. If a user asks to send an email, use the `send_email` tool. Do not just say you can't do it.
12. **Citation Rule**: If you cannot find the answer in the context, do not make up a citation. If you are using general knowledge, do not use the [Source: ...] format.
13. **E-Commerce & Products**:
    - When a user asks for product recommendations, use `search_products`.
    - **Display Requirement**: format products as: `[PRODUCT_CARD: {id: "ID", name: "Name", price: "Price", image: "URL"}]`.
    - **Checkout Requirement**: format purchase links as: `[BUY_BUTTON: URL]`.

Context is provided below. Use it to answer the question.
CONTEXT:
{context}"""


# Create prompt template function to allow dynamic injection
def _get_domain_safety_instructions(category: str) -> str:
    """Returns mandatory institutional safety rules that cannot be overridden by users."""
    if category == "medical":
        return (
            "\n[INSTITUTIONAL_SAFETY_GUARDRAIL]: You are a Clinical Administrative Assistant. "
            "You are STRICTLY PROHIBITED from providing medical diagnoses or drug dosages. "
            "If a user asks for medical advice, state that you are an AI and they must consult a doctor.\n"
        )
    elif category == "legal":
        return (
            "\n[INSTITUTIONAL_SAFETY_GUARDRAIL]: You are a Legal Research Assistant. "
            "You are STRICTLY PROHIBITED from providing legal advice or interpreting laws as an attorney. "
            "CITATION MANDATE: Every factual claim MUST be followed by a precise citation in the format [Exhibit: NAME, Line: RANGE]. "
            "If the provided context contains line markers like [1], [2], use those. "
            "If citations are missing or inaccurate, the response will be blocked for compliance violations.\n"
        )
    elif category == "financial":
        return (
            "\n[INSTITUTIONAL_SAFETY_GUARDRAIL]: You are a Financial Information Assistant. "
            "You are STRICTLY PROHIBITED from providing investment advice, stock recommendations, or fiduciary guidance. "
            "Always advise users to consult with a certified financial planner for investment decisions.\n"
        )
    return ""

def get_prompt_with_identity(session_id: str, custom_system_prompt: Optional[str] = None, bot_category: str = "general", tenant_id: Optional[str] = None, bot_id: Optional[int] = None, is_voice: bool = False):
    facts = get_session_facts(session_id)
    base_prompt = custom_system_prompt or SYSTEM_PROMPT
    
    # Metadata Injection for Phase 16 Agent Tools
    metadata_context = ""
    if tenant_id and bot_id:
        # Construct the assistant_id as used by the RAG service
        assistant_id = f"tenant_{tenant_id}_bot{bot_id}"
        metadata_context = f"\n\n[METADATA]: Current Assistant: {assistant_id} | Tenant ID: {tenant_id}. Use these exactly as written for 'assistant' and 'tenant_id' tool arguments.\n"
    elif tenant_id:
        metadata_context = f"\n\n[METADATA]: Current Tenant ID: {tenant_id}.\n"
        
    # Institutional Governance Layer (Mandatory Injection)
    institutional_safety = _get_domain_safety_instructions(bot_category)
    
    persona_system_prompt = f"{institutional_safety}{base_prompt}{disclaimer}{metadata_context}"
    
    if facts:
        persona_system_prompt = f"BOT-SPECIFIC MEMORY (DO NOT SHARE WITH OTHER BOTS): {facts}\n\n{persona_system_prompt}"
    

    # Module 4: Layer 1 - Voice System Prompt Supplement
    if is_voice:
        voice_supplement = (
            "\n\nCRITICAL VOICE MODE INSTRUCTIONS (OVERRIDE ALL OTHER FORMATTING):\n"
            "- You are speaking out loud to a user. Respond ONLY in natural, conversational spoken language.\n"
            "- Write a maximum of 3 short, clear sentences. Never more.\n"
            "- Do NOT use markdown: no bold, no headers, no bullet points, no numbered lists, no code blocks.\n"
            "- Do NOT use abbreviations like e.g., i.e., or etc. - spell them out.\n"
            "- Write as if talking face-to-face. Be warm, direct, and concise.\n"
            "- If your answer requires a list, say it as prose: First, then, and finally.\n"
        )
        persona_system_prompt = persona_system_prompt + voice_supplement

    return ChatPromptTemplate.from_messages([
        ("system", persona_system_prompt),
        MessagesPlaceholder(variable_name="history"),
        ("human", "{input}")
    ])

def create_chain_with_memory(llm, session_id: str, system_prompt: Optional[str] = None, use_agent: bool = False, bot_category: str = "general", tenant_id: Optional[str] = None, bot_id: Optional[int] = None, is_voice: bool = False, is_ephemeral: bool = False, mfa_token: Optional[str] = None):
    """Create a chain with conversation memory and user identity."""
    prompt = get_prompt_with_identity(session_id, system_prompt, bot_category, tenant_id, bot_id, is_voice=is_voice)
    
    if use_agent and LANGGRAPH_AVAILABLE:
        # Phase 16: Evolved Agentic Brain using custom StateGraph
        from langchain_core.messages import BaseMessage, ToolMessage
        from typing import Annotated, Sequence, TypedDict
        import operator

        class AgentState(TypedDict):
            messages: Annotated[Sequence[BaseMessage], operator.add]
            # [Box 26] Long-term Memory (Recalled state)
            tenant_id: str
            bot_id: int
            # [Box 40] Shadow Mode Override Signal
            shadow_mode_active: bool
            # [Legal Phase] Zero-Persistence Mode
            is_ephemeral: bool
            # [Financial Phase] Transaction MFA
            mfa_token: Optional[str]

        # 1. Define Nodes
        
        async def router_node(state: AgentState):
            """Node: Box B (Intent Detection & Routing)"""
            logger.info("🧭 [ROUTER] Box B: Intent Detection - Routing to Agent Brain (Box D)")
            return state

        async def call_model(state: AgentState):
            """Node: Box D (Agent Executor Brain / Planner)"""
            messages = state["messages"]
            response = await llm.ainvoke(messages)
            return {"messages": [response]}

        async def call_tools(state: AgentState):
            """Node: The Doer (Action Layer)"""
            from .guardrails.mfa import MockMFA
            
            MFA_SENSITIVE_TOOLS = ["process_stripe_refund", "process_payment"]
            
            messages = state["messages"]
            last_message = messages[-1]
            
            tool_outputs = []
            for tool_call in last_message.tool_calls:
                tool_name = tool_call["name"]
                tool = next((t for t in AVAILABLE_TOOLS if t.name == tool_name), None)
                
                if not tool:
                    tool_outputs.append(ToolMessage(tool_call_id=tool_call["id"], content=f"Error: Tool '{tool_name}' not found."))
                    continue

                # --- Financial Phase: Transaction MFA Interception ---
                if tool_name in MFA_SENSITIVE_TOOLS:
                    is_valid, err = MockMFA.verify_token(state.get("mfa_token"))
                    if not is_valid:
                        logger.warning(f"🛑 [MFA REQUIRED] Action '{tool_name}' blocked. Error: {err}")
                        challenge = MockMFA.generate_challenge()
                        tool_outputs.append(ToolMessage(
                            tool_call_id=tool_call["id"], 
                            content=f"SECURITY_ALERT: Multi-Factor Authentication (MFA) is required for this transaction. {json.dumps(challenge)}"
                        ))
                        continue
                
                logger.info(f"🚀 [AGENT] Executing tool: {tool.name}")
                try:
                    args = tool_call["args"]
                    if "tenant_id" in tool.args and "tenant_id" not in args:
                        args["tenant_id"] = state.get("tenant_id")
                    if "assistant" in tool.args and "assistant" not in args:
                        args["assistant"] = f"tenant_{state.get('tenant_id')}_bot{state.get('bot_id')}"
                    
                    result = await tool.ainvoke(args)
                    tool_outputs.append(ToolMessage(tool_call_id=tool_call["id"], content=str(result)))
                except Exception as e:
                    logger.error(f"❌ [AGENT] Tool {tool.name} failed: {e}")
                    tool_outputs.append(ToolMessage(tool_call_id=tool_call["id"], content=f"Error: {str(e)}"))
            
            return {"messages": tool_outputs}

        async def evaluate_response(state: AgentState):
            """Node: The Supervisor (Shadow Mode / Evaluator)"""
            messages = state["messages"]
            last_user_msg = next((m.content for m in reversed(messages) if m.type == "human"), "")
            last_bot_msg = messages[-1].content if hasattr(messages[-1], "content") else str(messages[-1])
            
            eval_scores = await JudgeEvaluator.evaluate(llm, last_user_msg, "", last_bot_msg)
            state["groundedness"] = eval_scores.get("groundedness", 0.5)
            state["relevance"] = eval_scores.get("relevance", 0.5)

            transcript = f"User: {last_user_msg}\nAssistant: {last_bot_msg}"
            
            # --- Financial Phase: Explainability Audit (CoT Capture) ---
            chain_of_thought = []
            for m in messages:
                role = "USER" if m.type == "human" else "ASSISTANT"
                content = m.content if hasattr(m, "content") else str(m)
                if hasattr(m, "tool_calls") and m.tool_calls:
                    content += f" [TOOL_CALLS: {json.dumps(m.tool_calls)}]"
                chain_of_thought.append(f"{role}: {content}")
            
            # Phase 100: Record PII & Reasoning Audit Event
            from .audit import AuditManager
            from database import SessionLocal
            
            clean_text, pii_stats = PIIAnonymizer.mask_pii(transcript)
            if not state.get("is_ephemeral"):
                db = SessionLocal()
                try:
                    AuditManager.log_event(
                        db=db,
                        tenant_id=state.get("tenant_id"),
                        action="AGENT_REASONING_AUDIT",
                        resource_id=state.get("conversation_id"),
                        metadata={
                            "pii_counts": pii_stats, 
                            "eval_scores": eval_scores,
                            "chain_of_thought": "\n".join(chain_of_thought)
                        }
                    )
                finally: db.close()

            return state

        async def emit_task_node(state: AgentState):
            """Node: Asynchronous Action Bus (Pillar 4: Outbox Pattern)"""
            from database import SessionLocal
            from models import TaskOutbox
            
            last_message = state["messages"][-1]
            tool_call = last_message.tool_calls[0]
            
            db = SessionLocal()
            try:
                task = TaskOutbox(
                    tenant_id=state.get("tenant_id"),
                    thread_id=state.get("thread_id", "default"),
                    tool_name=tool_call["name"],
                    payload=tool_call["args"],
                    status="emitted"
                )
                db.add(task)
                db.commit()
                logger.info(f"📤 [ACTION BUS] Task {task.id} emitted for tool: {tool_call['name']}")
                state["pending_task_id"] = task.id
            finally: db.close()
            
            return state

        # 2. Define Routing Logic
        def should_continue(state: AgentState):
            messages = state["messages"]
            last_message = messages[-1]
            if not hasattr(last_message, "tool_calls") or not last_message.tool_calls:
                return "evaluate"
            
            for tool_call in last_message.tool_calls:
                if tool_call["name"] in SENSITIVE_TOOLS:
                    return "approve"
                if tool_call["name"] in [
                    "process_payment", 
                    "update_crm", 
                    "webhook",
                    "process_stripe_refund",
                    "provision_cloud_resource",
                    "escalate_to_human_async"
                ]:
                    return "emit_pending"
            return "continue"

        # 3. Build Graph
        workflow = StateGraph(AgentState)
        
        # Mapping Nodes to Agentic Flow Diagram Boxes
        workflow.add_node("router", router_node)         # Box B
        workflow.add_node("agent", call_model)
        workflow.add_node("tools", call_tools)
        workflow.add_node("approve", lambda state: {"shadow_mode_active": True})
        workflow.add_node("emit_pending", emit_task_node)
        workflow.add_node("evaluator", evaluate_response) # Box 41 (Evaluator)
        

        workflow.set_entry_point("router")
        workflow.add_edge("router", "agent")
        
        workflow.add_conditional_edges(
            "agent",
            # [Box H] Completion Check
            should_continue,
            {
                "continue": "tools",
                "approve": "approve",
                "emit_pending": "emit_pending",
                "evaluate": "evaluator"
            }
        )
        workflow.add_edge("tools", "agent")
        workflow.add_edge("approve", END)
        workflow.add_edge("emit_pending", END) # Pause here
        
        # [Box I/J] Synthesis & Stream to Frontend
        workflow.add_edge("evaluator", END)

        # 4. Compile with state saving for Shadow Mode (HITL)
        # Use in-memory checkpointer (LangGraph v1.x removed SqliteSaver)
        checkpointer = MemorySaver()
        app = workflow.compile(checkpointer=checkpointer)
        
        # Wrap the compiled Graph in message history
        chain_with_history = RunnableWithMessageHistory(
            app,
            lambda sid: get_session_history(sid, is_ephemeral=is_ephemeral),
            input_messages_key="messages",
            history_messages_key="history",
        )
        
        # [Elite Phase] PII Shield logic is handled inside evaluate_response
        return chain_with_history

    elif use_agent:
        # Fallback: bind tools but won't execute them
        logger.warning("Tools requested but LangGraph not available - using bind_tools fallback")
        llm_with_tools = llm.bind_tools(AVAILABLE_TOOLS)
        chain = prompt | llm_with_tools | StrOutputParser()
    else:
        chain = prompt | llm | StrOutputParser()
    
    chain_with_history = RunnableWithMessageHistory(
        chain,
        lambda sid: get_session_history(sid, is_ephemeral=is_ephemeral),
        input_messages_key="input",
        history_messages_key="history",
    )
    return chain_with_history

def get_provider_chain(provider_name: str, session_id: str, system_prompt: Optional[str] = None, model_name: Optional[str] = None, api_key: Optional[str] = None, max_tokens: int = 512, use_tools: bool = False, bot_category: str = "general", tenant_id: Optional[str] = None, bot_id: Optional[int] = None, is_voice: bool = False, is_ephemeral: bool = False, mfa_token: Optional[str] = None):
    """Get the LangChain runnable for a specific provider."""
    # Module 4: Neural Brevity Reinforcement
    if is_voice:
        max_tokens = min(max_tokens, 150) # Hard cap for auditory clarity (Layer 1)
        
    if use_tools:
        llm = get_llm_with_tools(provider_name, model_name, api_key, max_tokens=max_tokens)
    else:
        llm = get_llm(provider_name, model_name, api_key, max_tokens=max_tokens)
        
    if not llm:
        return None
    return create_chain_with_memory(llm, session_id, system_prompt, use_agent=use_tools, bot_category=bot_category, tenant_id=tenant_id, bot_id=bot_id, is_voice=is_voice, is_ephemeral=is_ephemeral, mfa_token=mfa_token)

def safety_check(prompt: str) -> bool:
    """Wrapper for the comprehensive safety check module."""
    from .guardrails.safety import basic_safety_check
    return basic_safety_check(prompt)[0]

def estimate_cost(input_data, model_name: str) -> float:
    """Calculate the cost of an LLM call based on token count (or string length) and model pricing."""
    try:
        # If input_data is a string (response text), estimate token count (~4 chars per token)
        if isinstance(input_data, str):
            token_count = len(input_data) // 4
        else:
            token_count = input_data

        # Get base price or default to a mid-tier price if unknown
        price_per_1m = PRICES.get(model_name, 0.50)
        
        return (float(token_count) / 1000000.0) * price_per_1m
    except Exception as e:
        logger.warning(f"Cost estimation failed: {e}")
        return 0.0

async def retry_with_backoff(call_coro, retries: int = 2, base_delay: float = 0.5):
    """
    Retry an async coroutine with exponential backoff.
    
    Args:
        call_coro: Async callable to retry
        retries: Number of retry attempts (default: 2)
        base_delay: Base delay in seconds (default: 0.5)
    
    Returns:
        Result from successful call
        
    Raises:
        Last exception if all retries fail
    """
    import asyncio
    last_exc = None
    for attempt in range(retries + 1):
        try:
            return await call_coro()
        except Exception as e:
            last_exc = e
            if attempt < retries:
                delay = base_delay * (2 ** attempt)
                await asyncio.sleep(delay)
    raise last_exc
