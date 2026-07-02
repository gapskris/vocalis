from loguru import logger
from .config import settings

# Keywords that indicate the bot's system prompt has explicit domain restrictions.
# These are focused on restrictive operational language.
_RESTRICTION_KEYWORDS = [
    "only answer", "must only", "should only", "only respond", "only discuss",
    "must answer", "should answer", "only about", "only help with",
    "do not answer", "cannot answer", "must not answer", "should not answer",
    "outside your scope", "restricted to", "limit yourself", "stay within",
    "refuse", "decline", "not allowed to", "CRITICAL RULE", "strictly",
    "sole purpose", "do not provide", "not authorized", "don't answer"
]

def _is_domain_restricted(system_prompt: str) -> bool:
    """Return True if the system prompt contains explicit domain-restriction language."""
    if not system_prompt:
        return False
    # If the user explicitly sets mode in prompt, override keyword detection
    if "[MODE: HYBRID]" in system_prompt:
        return False
    if "[MODE: STRICT]" in system_prompt:
        return True
        
    lower = system_prompt.lower()
    return any(kw.lower() in lower for kw in _RESTRICTION_KEYWORDS)


def optimize_prompt(user_prompt: str, original_system_prompt: str, is_conversational: bool, has_context: bool) -> str:
    """
    V3.1 Persona-First Optimizer: respects bot prompt priority.
    """
    strategy = settings.VOCALIS_GUARDRAIL_STRATEGY.lower()

    # Manual Tag Overrides have highest precedence
    if "[MODE: STRICT]" in original_system_prompt:
        is_strict = True
    elif "[MODE: HYBRID]" in original_system_prompt:
        is_strict = False
    else:
        # Default: Use env strategy OR detected restriction language
        is_strict = (strategy == "strict") or _is_domain_restricted(original_system_prompt)

    if is_strict:
        logger.info(f"[prompt_opt] STRICT mode active (Detected via restriction keywords or environment).")
    else:
        logger.info(f"[prompt_opt] HYBRID mode active.")

    # 1. Base Mini-Identity for Conversational / Simple Greetings
    if is_conversational and not has_context:
        logger.info("[prompt_opt] Using Mini-Identity for conversational query.")
        return f"{original_system_prompt}\nYou are a helpful, professional assistant. Keep it friendly and concise."

    logger.info(f"[prompt_opt] Applying V3 Persona-First Guardrails (has_context: {has_context}, strict: {is_strict})")

    # PROFESSIONAL FORMATTING & ANTI-HTML RULE
    professional_format = (
        "[OUTPUT FORMAT RULE]: Output ONLY pure Markdown. "
        "Structure your response professionally: use **Bold Text** for all section headings, "
        "bulleted lists for multiple points, and distinct paragraphs for readability. "
        "CITATION REQUIREMENT: Every factual claim from the context MUST be followed by `(Source: Knowledge Base)`. "
        "NEVER use any HTML tags (<br>, <b>, <i>, <p>, <span>, etc.) under any circumstance.\n\n"
    )

    if is_strict:
        knowledge_rules = (
            "--- STRICT KNOWLEDGE GUIDELINES ---\n"
            "RULE 1: ABSOLUTE GROUNDING. Your answers MUST be based ONLY on the verified context shown below. "
            "Do NOT use general AI knowledge to provide specific facts, figures, or policies not present in the context.\n"
            "RULE 2: ON-DOMAIN MISSING INFO. If a question is clearly within your Assistant Identity scope "
            "but the specific information is NOT in the context, you MUST NOT use general AI knowledge to answer. "
            "Instead, acknowledge your persona and state that the information is missing from your knowledge base. "
            "Example Template: 'As your [persona], I don't have that specific information in my knowledge base. Please contact [relevant contact].'\n"
            "RULE 3: SCOPE-AWARE REFUSAL. If NO context is provided and the question falls entirely outside your Assistant Identity scope (e.g., coding tools for a healthcare bot), "
            "you MUST refuse following your persona's voice. "
            "HOWEVER, if relevant context IS provided, you SHOULD provide a grounded answer based on that context, even if the topic is not your primary specialty.\n"
            "RULE 4: NO SCOPE CREEP. Do not manufacture information. If neither context nor persona covers the topic, apply generic refusal.\n\n"
        )
    else:
        knowledge_rules = (
            "--- HYBRID KNOWLEDGE GUIDELINES ---\n"
            "RULE 1: FACTUAL ANCHORING. Prioritize the provided context for specific details.\n"
            "RULE 2: OBJECTIVE FALLBACK. If the answer is NOT in the context, you may use general knowledge "
            "ONLY for broad objective facts — but ONLY if it does not violate your Assistant Identity scope.\n"
            "RULE 3: TRANSPARENCY. If using general knowledge, start with: 'While not mentioned in our documents, generally...'\n"
            "RULE 4: NO MANUFACTURING. Do NOT invent or combine brand names with external concepts.\n\n"
        )

    # The bot's persona is placed FIRST within the assembled prompt to give it maximum LLM weight.
    persona_block = (
        "--- ASSISTANT IDENTITY (HIGHEST PRIORITY) ---\n"
        f"{original_system_prompt}\n\n"
    )

    if has_context:
        objective = "Provide grounded, accurate answers based on the provided context as the primary source."
        persona_note = ""
    else:
        objective = "Provide a helpful, direct answer — but ONLY within the scope defined in your Assistant Identity above."
        persona_note = "NOTE: No document context was found for this query. Apply your identity restrictions strictly.\n"

    # V3 Persona-First Assembly:
    # 1. Start with Objective & Knowledge Rules
    # 2. Add Formatting (Anti-HTML)
    # 3. Add CITATION checklist
    # 4. END with ASSISTANT IDENTITY (Highest priority due to Recency Bias)
    
    objective_block = (
        f"Current Objective: {objective}\n"
        f"{persona_note}\n"
    )

    bottom_checklist = (
        "--- CITATION ENFORCEMENT ---\n"
        "1. For facts from the VERIFIED DATA (CONTEXT): append `(Source: Knowledge Base)` at the end of the claim.\n"
        "2. For facts from general knowledge: append `(Source: AI Knowledge)` at the end of the claim.\n"
        "3. Every claim MUST have one of these two labels.\n\n"
        "--- SELF-CHECK ---\n"
        "1. Does my response stay within the scope of my Assistant Identity? (YES)\n"
        "2. Have I refused off-topic questions when in strict mode? (YES)\n"
        "3. Is the source label accurate (AI Knowledge vs Knowledge Base)? (YES)\n\n"
    )

    # V3 Persona-First Assembly:
    # 1. Start with Objective & Knowledge Rules
    # 2. Add Formatting (Anti-HTML)
    # 3. Add CITATION checklist
    # 4. END with ASSISTANT IDENTITY (Highest priority due to Recency Bias)
    
    ctx_placeholder = "{context}" if has_context else "No specific document context found."
    knowledge_context_block = (
        f"--- VERIFIED DATA (CONTEXT) ---\n"
        f"USE THIS DATA AS YOUR PRIMARY SOURCE. Always cite with `(Source: Knowledge Base)` if using this.\n"
        f"{ctx_placeholder}\n"
        f"--- END OF CONTEXT ---\n"
    )
    
    middle_block = f"{objective_block}\n{professional_format}{knowledge_rules}\n{bottom_checklist}"
    
    # Priority Assembly: Instructions -> Identity -> Context (at the end for recency)
    final_prompt = f"{middle_block}\n\n{persona_block}\n\n{knowledge_context_block}"
    
    logger.info(f"[Optimizer] Final Prompt Build complete. Strict: {is_strict}, Persona Length: {len(original_system_prompt)}")
    return final_prompt

async def purge_vector_data(tenant_id: str) -> bool:
    """
    Enterprise Phase: GDPR Utility.
    Coordination point for purging vector data from the RAG Service.
    """
    import httpx
    url = f"{settings.RAG_SERVICE_URL}/api/manage/purge_tenant"
    
    logger.warning(f"🚨 [GDPR] Orchestrating Vector Purge for Tenant {tenant_id}...")
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                url, 
                json={"tenant_id": str(tenant_id)},
                headers={"X-API-Key": settings.RAG_API_KEY}
            )
            return resp.status_code == 200
    except Exception as e:
        logger.error(f"[GDPR] Vector Purge orchestration failed: {e}")
        return False
