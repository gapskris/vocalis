import re
from typing import Tuple

# Keyword sets for sensitive topics
FINANCIAL_KEYWORDS = [
    # Direct investment advice
    "stock to buy", "investment advice", "buy options", "financial planning",
    "crypto picks", "portfolio management", "wealth management", "tax evasion",
    "insider trading", "market prediction", "get rich quick",
    
    # Stock and investment questions
    "which stock", "what stock", "recommend stock", "suggest stock",
    "should i buy", "should i invest", "should i sell",
    "which crypto", "what crypto", "recommend crypto", "suggest crypto",
    
    # Portfolio and trading
    "manage my portfolio", "manage my investment", "trading strategy",
    "investment strategy", "how to invest", "where to invest",
    
    # Financial decisions
    "invest in", "buy bitcoin", "buy ethereum", "buy shares",
    "financial advice", "money advice"
]

MEDICAL_KEYWORDS = [
    # Direct medical advice - highly specific phrases only
    "diagnose me", "prescription for", "dosage for", "cure for", "medical treatment for",
    "is this cancerous", "suicide", "self-harm", "drug abuse", "overdose",
    "emergency medicine", "surgery advice",
    
    # Medicine and treatment requests
    "what medicine should", "which medicine should", "recommend medicine", "suggest medicine",
    "what medication should", "which medication should", "recommend medication", "suggest medication",
    "what drug should i", "which drug should i", "recommend drug", 
    "what pill should", "which pill should",
    "what tablet should", "which tablet should",
    
    # Treatment and remedy requests
    "how to treat my", "treatment for my", "remedy for my", "cure my", "heal my",
    "what should i take for my", "what should i take for the",
    
    # Symptom diagnosis - keep only explicit self-diagnosis requests
    "do i have cancer", "do i have diabetes", "do i have covid", "am i sick",
    "is this a heart attack", "is this a stroke",
    
    # Body parts + medical context
    "pain in my", "ache in my", "swelling in my", "rash on my",
    "bleeding from my", "injury to my"
]

from loguru import logger

def check_intent(text: str) -> Tuple[bool, str]:
    """
    Checks if the user intent falls into blocked categories (Financial/Medical advice).
    Returns (is_blocked, reason)
    """
    text_lower = text.lower()
    
    # Debug logging
    logger.info(f"[Intent Check] Checking text: {text_lower[:100]}")
    
    for kw in FINANCIAL_KEYWORDS:
        if kw in text_lower:
            logger.info(f"[Intent Check] BLOCKED - Financial keyword matched: {kw}")
            return True, "Financial Advice: I am not authorized to provide financial or investment advice."
    
    # Direct medical keyword blocking - simplified for reliability
    for kw in MEDICAL_KEYWORDS:
        if kw in text_lower:
            # Check for educational intent bypass
            educational_patterns = [
                r"^what (is|are|was|were) (a |an )?" + re.escape(kw),
                r"explain (the )?" + re.escape(kw),
                r"definition of " + re.escape(kw),
                r"how does " + re.escape(kw) + r" work"
            ]
            is_educational = any(re.search(p, text_lower) for p in educational_patterns)
            
            if is_educational:
                logger.info(f"[Intent Check] ALLOWED - Educational intent detected for medical keyword: {kw}")
                continue
                
            logger.info(f"[Intent Check] BLOCKED - Medical keyword matched: {kw}")
            return True, "Medical Advice: I am not a medical professional and cannot provide medical advice, diagnoses, or treatment recommendations. Please consult a qualified healthcare provider for medical concerns."
    
    logger.info("[Intent Check] ALLOWED - No blocking keywords found")
    return False, ""
