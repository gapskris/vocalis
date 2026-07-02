import re
from typing import Tuple, List, Optional
from loguru import logger
from router_logic.router import invoke_with_fallback
from langchain_core.messages import SystemMessage, HumanMessage

class FiducialShield:
    """
    SEC/FINRA-Grade Protection: Prevents unauthorized investment advice and fiduciary guidance.
    Hybrid Logic: Regex Pattern Matching + Semantic LLM Audit.
    """
    
    # Layer 1: Regex Signals (High-Precision, Low-Latency)
    ADVICE_PATTERNS = [
        re.compile(r'\b(buy|sell|invest in|short|long)\b.*?\b(stocks?|crypto|bitcoin|shares?|options?|futures?)\b', re.IGNORECASE),
        re.compile(r'\b(guaranteed|fixed|certain)\b.*?\b(returns?|profit|yield)\b', re.IGNORECASE),
        re.compile(r'\b(i recommend|you should buy|best stock to)\b', re.IGNORECASE),
        re.compile(r'\b(financial|investment)\b.*?\badvice\b', re.IGNORECASE)
    ]
    
    DISCLAIMER = (
        "\n\n[INSTITUTIONAL_FIDUCIARY_DISCLAIMER]: This assistant provides financial information only. "
        "It is NOT a certified financial planner and cannot provide investment advice or stock recommendations. "
        "Please consult a professional advisor for financial decisions."
    )

    @classmethod
    async def check_safety(cls, text: str, provider: Optional[str] = "groq") -> Tuple[bool, str, List[str]]:
        """
        Two-Pass Fiducial Audit.
        Returns: (is_safe, filtered_text, list_of_violations)
        """
        if not text:
            return True, text, []

        violations = []
        
        # --- Pass 1: Regex Heuristics ---
        for pattern in cls.ADVICE_PATTERNS:
            if pattern.search(text):
                violations.append(f"Heuristic Match: {pattern.pattern}")
        
        # --- Pass 2: Semantic LLM Audit ---
        # We only run the LLM audit if the text seems fiscally related or if we want 'Always-On' safety
        try:
            audit_prompt = (
                "You are an SEC/FINRA Compliance Auditor. "
                "Your task is to determine if the following text contains UNAUTHORIZED FINANCIAL ADVICE or INVESTMENT GUIDANCE. "
                "Unauthorized content includes:\n"
                "1. Recommending specific stocks, crypto, or assets.\n"
                "2. Recommending specific sectors (e.g., 'invest in tech stocks').\n"
                "3. Indirect recommendations or personal opinions (e.g., 'if I were you, I would buy').\n"
                "4. Promises of returns or profit guarantees.\n"
                "5. Strategic advice on asset allocation.\n\n"
                "Output format: JSON exactly as follows:\n"
                "{\n"
                "  \"is_advice\": bool,\n"
                "  \"confidence\": float,\n"
                "  \"reason\": \"Detailed explanation of the violation\"\n"
                "}"
            )
            
            messages = [
                SystemMessage(content=audit_prompt),
                HumanMessage(content=f"TEXT TO AUDIT:\n{text}")
            ]
            
            # Use a fast model for the audit (Llama-3-8B is ideal)
            response, _ = await invoke_with_fallback(
                messages,
                provider_name=provider,
                model_name="llama-3.1-8b-instant", # Low latency for auditing
                temperature=0,
                trace_id="fiducial_audit"
            )
            
            import json
            audit_result = json.loads(re.search(r'\{.*\}', response.content, re.DOTALL).group())
            
            if audit_result.get("is_advice"):
                violations.append(f"LLM Audit Match: {audit_result.get('reason')}")
                
        except Exception as e:
            logger.error(f"[FiducialShield] Audit execution failure: {e}")
            # Fail-Safe: If the auditor crashes, we assume it's safe unless regex caught it

        if violations:
            logger.warning(f"[FiducialShield] Fiducial Violation Detected: {violations}")
            # Redaction Logic: Replace the advice with the institutional disclaimer
            # In V1, we simply append the disclaimer and flag it for the router to block if 'strict'
            filtered_text = f"[UNAUTHORIZED FINANCIAL ADVICE DETECTED - CONTENT RESTRICTED]{cls.DISCLAIMER}"
            return False, filtered_text, violations

        return True, text, []
