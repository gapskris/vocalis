from loguru import logger
from typing import Optional, List, Dict, Any
import json
import re
from router_logic.router import invoke_with_fallback
from langchain_core.messages import SystemMessage, HumanMessage

async def verify_groundedness(
    answer: str, 
    context: str, 
    persona: Optional[str] = None,
    provider: Optional[str] = None, 
    trace_id: str = "internal_verification"
) -> Dict[str, Any]:
    """
    Zero Gap Fidelity: Post-generation Semantic Verification Layer.
    Ensures that the generated answer is strictly grounded in the provided context.
    """
    if not answer or (not context and not persona):
        return {"is_grounded": False, "score": 0.0, "reason": "Missing answer and both context/persona sources."}

    logger.info(f"[Verifier] Starting groundedness check for trace_id: {trace_id}")

    try:
        system_prompt = (
            "You are a High-Fidelity NLI (Natural Language Inference) Auditor. "
            "Your task is to determine if the 'Answer' provided is strictly supported by the 'KNOWLEDGE SOURCES' (Context and/or Assistant Identity).\n\n"
            "Rules:\n"
            "1. Information in the Answer MUST be found in either the Context or the Assistant Identity Persona.\n"
            "2. CITATION INTEGRITY (ZERO TOLERANCE): If the Persona includes a 'CITATION MANDATE', every factual claim in the Answer MUST have a precise citation like [Exhibit: NAME, Line: RANGE]. "
            "3. ABSENCE OF CITATION: If a 'CITATION MANDATE' is active and the Answer contains factual claims without these markers, you MUST set 'is_grounded': false and 'score': 0.0. No exceptions.\n"
            "4. Hallucination Check: Verify that the cited Exhibit and Line Range actually contain the claim. If the citation is fake or wrong, set 'is_grounded': false.\n"
            "5. Technical Claims: Be extremely pedantic. Any invention of dates, exhibit IDs, or policy numbers results in 'is_grounded': false.\n"
            "6. Polite refusals based on persona rules are grounded.\n\n"
            "Output format: JSON exactly as follows:\n"
            "{\n"
            "  \"is_grounded\": bool,\n"
            "  \"score\": float (0.0 to 1.0),\n"
            "  \"reason\": \"Brief explanation. If blocked for missing citations, state 'REJECTED: MISSING MANDATORY CITATIONS'.\"\n"
            "}"
        )

        user_content = f"ASSISTANT IDENTITY (PERSONA):\n{persona or 'None'}\n\nCONTEXT:\n{context}\n\nANSWER:\n{answer}"
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_content)
        ]

        # Use temperature 0 for deterministic verification
        response, provider_used = await invoke_with_fallback(
            messages,
            provider_name=provider,
            temperature=0,
            trace_id=trace_id
        )

        # Robust JSON extraction
        content = response.content.strip()
        
        # Clean markdown code blocks if the model wrapped it
        if content.startswith("```json"):
            content = content[7:]
        elif content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            try:
                result = json.loads(json_match.group())
                logger.info(f"[Verifier] Groundedness: {result.get('is_grounded')} (Score: {result.get('score')})")
                
                # Hard-enforce boolean typing as LLMs sometimes return strings
                if isinstance(result.get('is_grounded'), str):
                    result['is_grounded'] = result['is_grounded'].lower() == 'true'
                    
                return result
            except json.JSONDecodeError as e:
                logger.error(f"[Verifier] JSON Parse Error: {e} on content: {content}")
                return {"is_grounded": False, "score": 0.0, "reason": "Systematic Audit Error: Invalid JSON structure from Evaluator Model."}
        
        return {"is_grounded": False, "score": 0.0, "reason": "Failed to parse verifier output JSON."}

    except Exception as e:
        logger.error(f"[Verifier] Verification layer execution failure: {e}")
        # SECURE FAIL-SAFE: If the verifier crashes, we MUST assume it is NOT grounded (Block by Default)
        return {"is_grounded": False, "score": 0.0, "reason": f"Systematic Audit Error: {str(e)}. Defaulting to BLOCK."}
