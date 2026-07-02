import re

# HIPAA-Compliant PII Redaction Patterns
PII_PATTERNS = {
    "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
    "EMAIL": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
    "PHONE": r"\b(?:\+?1[-. ]?)?\(?([2-9][0-8][0-9])\)?[-. ]?([2-9][0-9]{2})[-. ]?([0-9]{4})\b",
    "CREDIT_CARD": r"\b(?:\d[ -]*?){13,16}\b",
    "DOB": r"\b(?:\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\b",
    "IPV4": r"\b(?:\d{1,3}\.){3}\d{1,3}\b"
}

def mask_sensitive_data(text: str) -> str:
    """
    Masks PII/PHI identifiers in text to ensure HIPAA compliance.
    Replaces matches with [REDACTED <TYPE>].
    """
    if not text:
        return ""
    
    redacted_text = text
    for pii_type, pattern in PII_PATTERNS.items():
        redacted_text = re.sub(pattern, f"[REDACTED {pii_type}]", redacted_text)
        
    return redacted_text

def contains_pii(text: str) -> bool:
    """Check if the text contains any identifiable PII."""
    for pattern in PII_PATTERNS.values():
        if re.search(pattern, text):
            return True
    return False
