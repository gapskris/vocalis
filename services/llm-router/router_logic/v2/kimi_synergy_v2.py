from loguru import logger
from typing import List, Dict, Any, Tuple
from router_logic.guardrails.pii import PIIAnonymizer 

class KimiSynergyV2:
    """
    Vocalis V2 Pillar 3: Kimi 2.6 Strategic Synergy.
    Hardened with Sovereign Privacy & Redaction Hooks.
    """

    MAX_KIMI_TOKENS = 2000000 
    REGULATED_VERTICALS = ["legal", "medical", "healthcare", "finance"]

    def __init__(self):
        self.redactor = PIIAnonymizer()

    @staticmethod
    def should_bypass_rag(doc_token_count: int, vertical: str) -> bool:
        """
        Determines if a document should bypass RAG and go directly into context.
        """
        if doc_token_count < KimiSynergyV2.MAX_KIMI_TOKENS and vertical in KimiSynergyV2.REGULATED_VERTICALS:
            logger.info(f"⚡ [V2 SYNERGY] RAG-less Bypass Triggered. Context within 2M Kimi Window.")
            return True
        return False

    def _should_stay_local(self, text: str, vertical: str) -> bool:
        """
        Institutional Rule: If Legal Privilege is detected, 
        NEVER send to the cloud, even if redacted.
        """
        if vertical == "legal":
            PRIVILEGE_MARKERS = ["privileged", "attorney-client", "work product", "confidential legal"]
            if any(marker in text.lower() for marker in PRIVILEGE_MARKERS):
                logger.warning("🛡️ [V2 PRIVACY] Legal Privilege Detected. FORCING LOCAL SOVEREIGNTY.")
                return True
        return False

    async def prepare_sovereign_context(self, text: str, vertical: str = "general") -> Tuple[str, str]:
        """
        Hardens the privacy layer before cloud ingestion.
        Vertical-aware redaction for PHI (Medical) and Financial PII.
        """
        if self._should_stay_local(text, vertical):
            return text, "LOCAL"
            
        # 1. Base PII Redaction
        redacted_text = self.redactor.mask_pii(text)
        
        # 2. Vertical-Specific Hardening
        import re
        if vertical == "medical":
            # Mask Patient Identifiers, medical record numbers, etc.
            redacted_text = re.sub(r"(?i)MRN\s?(\d+)", "[MED_ID_REDACTED]", redacted_text)
            redacted_text = re.sub(r"(?i)SSN\s?(\d{3}-\d{2}-\d{4})", "[PII_REDACTED]", redacted_text)
        elif vertical == "finance":
            # Mask Portfolio IDs, Bank Account Numbers, and Tax IDs
            redacted_text = re.sub(r"(?i)Account\s?(\d{8,12})", "[BANK_ACC_REDACTED]", redacted_text)
            redacted_text = re.sub(r"(?i)Portfolio\s?([A-Z0-9\-]{6,})", "[PORTFOLIO_ID_REDACTED]", redacted_text)
            
        return redacted_text, "CLOUD"

    @staticmethod
    def construct_long_context_prompt(document_full_text: str, user_query: str, mode: str = "CLOUD") -> str:
        """
        Constructs the prompt.
        """
        prefix = "[VERIFIED SOVEREIGN CONTEXT]" if mode == "LOCAL" else "[REDACTED INSTITUTIONAL CONTEXT]"
        
        return (
            f"{prefix}:\n{document_full_text}\n\n"
            f"User Query: {user_query}\n\n"
            "Requirement: Use the entire context above to provide a deterministic answer."
        )

    @staticmethod
    def apply_neural_brevity(raw_response: str) -> str:
        """
        Task 3.3: Neural Brevity Post-Processor.
        """
        optimized = raw_response
        TRANSFORMS = {
            "Paragraph ": "item ",
            "ICD-10 Code ": "Code ",
            "[SOURCE: DETERMINISTIC FIDELITY]": "[Verified Source]",
            "[SOURCE: SEMANTIC MATCH]": "[General Knowledge]"
        }
        for verbose, concise in TRANSFORMS.items():
            optimized = optimized.replace(verbose, concise)
        return optimized
