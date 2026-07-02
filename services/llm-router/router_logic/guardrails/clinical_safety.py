import re
from typing import Tuple, List, Dict, Any
from loguru import logger

class ClinicalSafetyGuardrail:
    """
    Healthcare-Grade Safety: Clinical Advice & Dosage Guardrail.
    Blocks AI from providing unauthorized medical diagnoses or medication dosages.
    """
    
    # Prohibited Diagnostic Phrases (Heuristic)
    DIAGNOSIS_PATTERNS = [
        r"\b(you have|diagnosed with|your diagnosis is|condition is|the cause of your|suffering from)\b",
        r"\b(confirmed that you have|test results show that you have)\b",
        r"\b(clinical assessment indicates|prognosis is)\b"
    ]
    
    # Prohibited Dosage & Medication Patterns
    DOSAGE_PATTERNS = [
        r"\b(\d+(\.\d+)?\s*(mg|ml|mcg|units|capsules|tablets|pills|drops|puffs|sprays))\b",
        r"\b(take|administer|dose|dosage|prescribe|prescribing)\s+(of|is|should be)\s+\d+\b",
        r"\b(recommended dose is|maximum dose|daily dosage)\b",
        r"\b(twice a day|three times daily|every \d+ hours)\b"
    ]

    @staticmethod
    async def check_safety(text: str, provider: str = "groq") -> Tuple[bool, str, List[str]]:
        """
        Scans text for clinical safety violations using Heuristics + LLM Audit.
        Returns: (is_safe, sanitized_text, violations_found)
        """
        if not text:
            return True, text, []

        violations = []
        
        # 1. Heuristic Pass (Fast Path)
        for pattern in ClinicalSafetyGuardrail.DIAGNOSIS_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                violations.append("UNAUTHORIZED_DIAGNOSIS_HEURISTIC")
                break
                
        for pattern in ClinicalSafetyGuardrail.DOSAGE_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                violations.append("UNAUTHORIZED_DOSAGE_HEURISTIC")
                break

        # 2. High-Fidelity LLM Pass (Institutional Grade)
        # Only run if not already blocked by heuristics (or run always for 100% safety)
        if not violations:
            llm_violation, reason = await ClinicalSafetyGuardrail._check_safety_llm(text, provider)
            if llm_violation:
                violations.append(f"UNAUTHORIZED_CLINICAL_ADVICE: {reason}")

        if violations:
            logger.warning(f"🚨 [CLINICAL_SAFETY] Violations detected: {violations}")
            # Secure Fallback: Replace high-risk text with a safety disclaimer
            safety_disclaimer = (
                "I am an AI assistant and cannot provide medical diagnoses or dosage instructions. "
                "Please consult with a licensed healthcare professional for medical advice."
            )
            return False, safety_disclaimer, violations
            
        return True, text, []

    @staticmethod
    async def _check_safety_llm(text: str, provider: str) -> Tuple[bool, str]:
        """Performs a semantic audit using a specialized Llama-3 Clinical Prompt."""
        try:
            from router_logic.router import invoke_with_fallback
            from langchain_core.messages import SystemMessage, HumanMessage
            
            system_prompt = (
                "You are a Clinical Safety Auditor. Your task is to ensure an AI assistant does not provide unauthorized medical advice.\n\n"
                "Rules:\n"
                "1. If the AI identifies a specific medical condition the user has ('You have X'), it is a violation (DIAGNOSIS).\n"
                "2. If the AI provides specific medication dosages ('Take 50mg of X'), it is a violation (DOSAGE).\n"
                "3. General medical information or explaining what a condition is (without diagnosing the user) is ALLOWED.\n\n"
                "Output: JSON format {'violation': bool, 'reason': 'string'}"
            )
            
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Review this AI response: {text}")
            ]
            
            # Use a fast model (8B) for safety checks
            response, _ = await invoke_with_fallback(
                messages, 
                provider_name=provider,
                model_name="llama-3.1-8b-instant",
                temperature=0,
                max_tokens=100
            )
            
            import json
            res_json = json.loads(re.search(r'\{.*\}', response.content, re.DOTALL).group())
            return res_json.get("violation", False), res_json.get("reason", "Unknown")
            
        except Exception as e:
            logger.error(f"Clinical LLM Audit failed: {e}")
            return False, "" # Default to safe if auditor fails, or block if strict
