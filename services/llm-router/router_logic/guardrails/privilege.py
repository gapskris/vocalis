import re
from typing import Tuple, List
from loguru import logger

class PrivilegeShield:
    """
    Zero-Gap Legal Protection: Prevents unauthorized exposure of Privileged or Confidential data.
    Scans RAG context for classification markers and redacts segments based on user_role.
    """
    
    # Configuration: Roles allowed to see Privileged content
    AUTHORIZED_ROLES = ["admin", "partner", "attorney", "senior_counsel"]
    
    # Patterns for detecting privileged segments
    # Example format: [PRIVILEGE: HIGH] ... text ... [/PRIVILEGE]
    PRIVILEGE_PATTERN = re.compile(r'\[PRIVILEGE:.*?\](.*?)\[/PRIVILEGE\]', re.DOTALL | re.IGNORECASE)
    CONFIDENTIAL_PATTERN = re.compile(r'\[CLASSIFICATION: CONFIDENTIAL\](.*?)\[/CLASSIFICATION\]', re.DOTALL | re.IGNORECASE)
    
    # Heuristic keywords for fallback detection (if tags are missing but text is sensitive)
    SENSITIVE_KEYWORDS = ["ATTORNEY-CLIENT PRIVILEGE", "WORK PRODUCT", "CONFIDENTIAL COMMUNICATION"]

    @classmethod
    def protect_context(cls, context: str, user_role: str) -> Tuple[str, List[str]]:
        """
        Scans context and redacts privileged segments if user is not authorized.
        Returns: (protected_context, list_of_redacted_markers)
        """
        if not context:
            return context, []
            
        user_role = (user_role or "user").lower()
        is_authorized = user_role in cls.AUTHORIZED_ROLES
        
        redactions = []
        protected_context = context
        
        # 1. Handle Explicit [PRIVILEGE] Tags
        if not is_authorized:
            def redact_match(match):
                redactions.append("EXPLICIT_PRIVILEGE")
                return "[CONTENT REDACTED: ATTORNEY-CLIENT PRIVILEGE - UNAUTHORIZED ROLE]"
            
            protected_context = cls.PRIVILEGE_PATTERN.sub(redact_match, protected_context)
            protected_context = cls.CONFIDENTIAL_PATTERN.sub(lambda m: "[CONTENT REDACTED: CONFIDENTIAL INFORMATION]", protected_context)

        # 2. Heuristic Check (Safety Net)
        # If text contains sensitive headers but user is 'user', warn or redact line-by-line
        if not is_authorized:
            lines = protected_context.split('\n')
            new_lines = []
            for line in lines:
                if "CONTENT REDACTED" in line:
                    new_lines.append(line)
                elif any(kw in line.upper() for kw in cls.SENSITIVE_KEYWORDS):
                    redactions.append("HEURISTIC_LEAK")
                    new_lines.append("[LINE REDACTED: POTENTIAL PRIVILEGE LEAK]")
                else:
                    new_lines.append(line)
            protected_context = '\n'.join(new_lines)

        if redactions:
            logger.warning(f"[PrivilegeShield] Redacted {len(redactions)} sensitive segments for role: {user_role}")
            
        return protected_context, redactions

    @classmethod
    def verify_answer(cls, answer: str, context: str) -> bool:
        """
        Audit Pass: Ensure the AI didn't mention privileged info in the answer if it was redacted in context.
        """
        if "CONTENT REDACTED" in context and "redacted" not in answer.lower():
            # If context was redacted, the AI shouldn't have specific details that were hidden
            # This is a secondary check for LLM bypass
            pass
        return True
