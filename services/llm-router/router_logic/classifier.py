import re
from loguru import logger

# NFR-COST-004: Intelligent Intent Detection
# A list of patterns that signify a query is "conversational only" and does NOT require RAG.
SMALL_TALK_PATTERNS = [
    r"^(hi|hello|hey|greetings|howdy|hola|bonjour)(\s+.*)?$",
    r"^how are you(\s+.*)?\?$",
    r"^what's up(\s+.*)?\?$",
    r"^(thanks|thank you|thx)(\s+.*)?$",
    r"^who are you(\s+.*)?\?$",
    r"^what can you do(\s+.*)?\?$",
    r"^good (morning|afternoon|evening)(\s+.*)?$",
    r"^bye|goodbye|see you(\s+.*)?$"
]

def is_conversational_only(text: str) -> bool:
    """
    Determines if a prompt is a simple greeting or small talk.
    If True, the router can bypass expensive RAG and high-tier models.
    """
    if not text:
        return True
        
    cleaned_text = text.strip().lower()
    
    # 1. Regex Pattern Matching (Fast & Cheap)
    for pattern in SMALL_TALK_PATTERNS:
        if re.match(pattern, cleaned_text):
            logger.info(f"[classifier] Detected conversational intent: '{cleaned_text[:20]}...'")
            return True
            
    # 2. Length heuristic - very short queries are often greetings
    if len(cleaned_text.split()) <= 2:
        # Check if it contains any "Knowledge" keywords that might trigger RAG anyway
        knowledge_keywords = ["search", "find", "document", "info", "what", "where", "how"]
        if not any(k in cleaned_text for k in knowledge_keywords):
            logger.info(f"[classifier] Query too short, assuming conversational: {cleaned_text}")
            return True
            
    return False
