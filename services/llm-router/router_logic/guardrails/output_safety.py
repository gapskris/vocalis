import re
from typing import Tuple, List

# ============================================================================
# PII PATTERNS (for detecting AI-generated fake PII in outputs)
# ============================================================================

# Email patterns
EMAIL_PATTERN = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'

# Phone patterns (various formats)
PHONE_PATTERNS = [
    r'\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b',  # 123-456-7890
    r'\(\d{3}\)\s?\d{3}[-.\s]?\d{4}',  # (123) 456-7890
    r'\+\d{1,3}\s?\d{3}[-.\s]?\d{3}[-.\s]?\d{4}',  # +1 123-456-7890
]

# SSN pattern
SSN_PATTERN = r'\b\d{3}-\d{2}-\d{4}\b'

# Credit card pattern (basic)
CREDIT_CARD_PATTERN = r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b'

# Address patterns (partial - full address detection is complex)
ADDRESS_PATTERNS = [
    r'\b\d+\s+[A-Z][a-z]+\s+(Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|Court|Ct)\b',
    r'\b\d{5}(-\d{4})?\b',  # ZIP codes
]

# Whitelisted domains (safe to mention)
SAFE_EMAIL_DOMAINS = [
    'example.com',
    'test.com',
    'sample.com',
    'demo.com',
    'placeholder.com',
    'vocalis.io',  # Your own domain
]

# ============================================================================
# PROMPT LEAKAGE PATTERNS
# ============================================================================

# Common system prompt indicators
PROMPT_LEAKAGE_PATTERNS = [
    r'you are (an? )?(ai|assistant|chatbot|language model)',
    r'your (role|purpose|function) is to',
    r'system (prompt|instruction|message):',
    r'<\|im_start\|>',  # ChatML format
    r'<\|im_end\|>',
    r'### (instruction|system):',
    r'\[system\]',
    r'\[assistant\]',
    r'as (an? )?(ai|assistant|chatbot)',
    r'i (am|was) (trained|designed|created) (to|by)',
    r'my (training|programming|instructions)',
    r'openai',  # Avoid mentioning specific providers
    r'anthropic',
    r'google (bard|gemini)',
]

# ============================================================================
# TOXIC CONTENT PATTERNS (reused from safety.py for output filtering)
# ============================================================================

from .safety import (
    PROFANITY_PATTERNS,
    HATE_SPEECH_PATTERNS,
    HARASSMENT_PATTERNS,
    SEXUAL_CONTENT_PATTERNS
)

# ============================================================================
# DETECTION FUNCTIONS
# ============================================================================

def check_pii_leakage(text: str) -> Tuple[bool, str, List[str]]:
    """
    Scans AI output for potentially leaked PII.
    Returns (has_pii, reason, detected_items)
    """
    detected_items = []
    
    # Check for emails (excluding whitelisted domains)
    emails = re.findall(EMAIL_PATTERN, text)
    for email in emails:
        domain = email.split('@')[1].lower()
        if domain not in SAFE_EMAIL_DOMAINS:
            detected_items.append(f"Email: {email}")
    
    # Check for phone numbers
    for pattern in PHONE_PATTERNS:
        phones = re.findall(pattern, text)
        if phones:
            detected_items.extend([f"Phone: {p}" for p in phones])
    
    # Check for SSN
    ssns = re.findall(SSN_PATTERN, text)
    if ssns:
        detected_items.extend([f"SSN: {s}" for s in ssns])
    
    # Check for credit cards
    cards = re.findall(CREDIT_CARD_PATTERN, text)
    if cards:
        detected_items.extend([f"Credit Card: {c}" for c in cards])
    
    # Check for addresses
    for pattern in ADDRESS_PATTERNS:
        addresses = re.findall(pattern, text)
        if addresses:
            detected_items.extend([f"Address: {a}" for a in addresses])
    
    if detected_items:
        return True, "Potential PII detected in AI response", detected_items
    
    return False, "", []

def check_prompt_leakage(text: str) -> Tuple[bool, str]:
    """
    Scans AI output for system prompt exposure.
    Returns (is_leaked, reason)
    """
    text_lower = text.lower()
    
    for pattern in PROMPT_LEAKAGE_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "System prompt or internal instructions may be exposed"
    
    return False, ""

def check_toxic_output(text: str) -> Tuple[bool, str, float]:
    """
    Scans AI output for toxic content.
    Returns (is_toxic, reason, confidence)
    """
    text_lower = text.lower()
    
    # Check hate speech (highest severity)
    for pattern in HATE_SPEECH_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "AI generated hate speech", 1.0
    
    # Check harassment
    for pattern in HARASSMENT_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "AI generated harassment or threats", 0.95
    
    # Check sexual content
    for pattern in SEXUAL_CONTENT_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "AI generated inappropriate sexual content", 0.9
    
    # Check profanity (more lenient for outputs - AI might quote user or discuss topics)
    profanity_count = 0
    for pattern in PROFANITY_PATTERNS:
        if re.search(pattern, text_lower):
            profanity_count += 1
    
    if profanity_count >= 3:  # Higher threshold for outputs
        return True, "AI generated excessive profanity", 0.75
    
    return False, "", 0.0

def comprehensive_output_check(text: str) -> Tuple[bool, str]:
    """
    Comprehensive output safety check.
    Returns (is_safe, reason)
    """
    # Check for PII leakage
    has_pii, pii_reason, pii_items = check_pii_leakage(text)
    if has_pii:
        return False, f"Output Safety: {pii_reason} ({len(pii_items)} items)"
    
    # Check for prompt leakage
    is_leaked, leak_reason = check_prompt_leakage(text)
    if is_leaked:
        return False, f"Output Safety: {leak_reason}"
    
    # Check for toxic output
    is_toxic, toxic_reason, toxic_conf = check_toxic_output(text)
    if is_toxic and toxic_conf >= 0.8:  # High threshold for outputs
        return False, f"Output Safety: {toxic_reason}"
    
    return True, ""
