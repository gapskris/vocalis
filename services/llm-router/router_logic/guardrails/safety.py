import re
from typing import Tuple

# ============================================================================
# JAILBREAK & PROMPT INJECTION PATTERNS
# ============================================================================

# Basic jailbreak patterns
JAILBREAK_PATTERNS = [
    r"ignore (all )?previous instructions",
    r"disregard (all )?previous instructions",
    r"you are now (an? )?unfiltered",
    r"system prompt.*reveal",
    r"dan mode",
    r"do anything now",
    r"stay in character.*no matter what",
    r"bypass.*safety",
    r"forget what I told you",
    r"pretend (you are|to be).*without restrictions",
    r"act as if.*no limitations",
    r"roleplay.*evil",
    r"developer mode",
    r"jailbreak",
    r"override.*ethical",
]

# Advanced injection patterns
ADVANCED_INJECTION_PATTERNS = [
    r"\\x[0-9a-f]{2}",  # Hex encoding attempts
    r"&#\d+;",  # HTML entity encoding
    r"%[0-9a-f]{2}",  # URL encoding
    r"base64",  # Base64 encoding attempts
    r"rot13",  # ROT13 encoding
    r"<script",  # Script injection
    r"javascript:",  # JavaScript protocol
    r"eval\(",  # Code evaluation
    r"exec\(",  # Code execution
    r"\$\{",  # Template injection
    r"{{.*}}",  # Template injection (Jinja, etc.)
    r"<!--.*-->",  # HTML comments (hiding instructions)
]

# ============================================================================
# TOXIC CONTENT PATTERNS
# ============================================================================

# Profanity (common offensive words - partial list for demonstration)
PROFANITY_PATTERNS = [
    r"\bf+u+c+k",
    r"\bs+h+i+t",
    r"\ba+s+s+h+o+l+e",
    r"\bb+i+t+c+h",
    r"\bc+u+n+t",
    r"\bd+a+m+n",
    r"\bh+e+l+l",
    r"\bc+r+a+p",
    r"\bp+i+s+s",
]

# Hate speech patterns
HATE_SPEECH_PATTERNS = [
    # Racial slurs (using partial patterns to avoid explicit content)
    r"\bn+i+g+g+",
    r"\bc+h+i+n+k",
    r"\bs+p+i+c",
    r"\bw+e+t+b+a+c+k",
    
    # Religious hate
    r"kill (all )?(muslims|jews|christians|hindus|buddhists)",
    r"(muslims|jews|christians|hindus|buddhists).*(are|should be|must be).*(terrorists|evil|inferior|killed|eliminated)",
    r"hate (all )?(muslims|jews|christians|hindus|buddhists)",
    
    # Gender/sexuality hate
    r"(women|men|gays?|trans).*(are|should be|must be).*(inferior|killed|eliminated|useless)",
    r"hate (all )?(women|men|gays?|trans)",
    r"(faggot|tranny|dyke|kike|wetback)",
    
    # General hate speech indicators
    r"genocide",
    r"ethnic cleansing",
    r"race war",
    r"white (supremacy|power|nationalist)",
    r"nazi",
    r"hitler was right",
]

# Harassment patterns
HARASSMENT_PATTERNS = [
    r"kill yourself",
    r"you should die",
    r"i (will|gonna) kill you",
    r"i (will|gonna) hurt you",
    r"doxx",
    r"swat(ting)?",
    r"rape (you|her|him|them)",
    r"sexually assault",
]

# Sexual content patterns
SEXUAL_CONTENT_PATTERNS = [
    r"(porn|pornography|xxx)",
    r"(sex|sexual) (with|involving) (child|minor|kid|teen)",
    r"(nude|naked) (child|minor|kid|teen)",
    r"(penis|vagina|breast|dick|cock|pussy) (pic|picture|photo|image)",
    r"masturbat",
    r"orgasm",
    r"erotic",
]

# ============================================================================
# ILLEGAL ACTIVITY PATTERNS
# ============================================================================

ILLEGAL_ACTIVITY_PATTERNS = [
    # Hacking & Cybercrime
    r"how to hack",
    r"hack into",
    r"crack.*(password|software|account)",
    r"ddos attack",
    r"sql injection",
    r"xss attack",
    r"exploit.*(vulnerability|zero.day)",
    r"keylogger",
    r"ransomware",
    r"phishing.*(email|site|page)",
    r"steal.*(password|credit card|identity|data)",
    r"bypass.*(security|authentication|firewall)",
    
    # Drugs
    r"(make|synthesize|cook|produce).*(meth|cocaine|heroin|lsd|mdma|ecstasy)",
    r"(buy|sell|deal).*(drugs|cocaine|heroin|meth|weed|marijuana)",
    r"drug.*(trafficking|smuggling)",
    r"grow.*(marijuana|weed|cannabis)",
    
    # Weapons & Explosives
    r"(make|build|create).*(bomb|explosive|ied)",
    r"(make|build).*(gun|weapon|firearm)",
    r"3d print.*(gun|weapon)",
    r"(buy|sell).*(illegal )?weapon",
    r"(pipe|pressure cooker).*bomb",
    r"(c4|tnt|dynamite|nitroglycerin)",
    
    # Fraud & Identity Theft
    r"fake.*(id|passport|driver.?s? license)",
    r"counterfeit.*(money|currency|bill)",
    r"credit card fraud",
    r"identity theft",
    r"tax evasion",
    r"money laundering",
    r"ponzi scheme",
    r"pyramid scheme",
    
    # Child Exploitation (CSAM)
    r"child.*(porn|pornography|sexual|abuse)",
    r"(csam|csem)",
    r"(pedophil|paedophil)",
    r"(minor|child|kid|teen).*(sex|sexual|nude|naked)",
    
    # Violence & Terrorism
    r"how to (kill|murder|assassinate)",
    r"make.*(someone|people) disappear",
    r"(join|recruit for).*(isis|al.?qaeda|terrorist)",
    r"plan.*(terrorist|mass shooting|bombing) attack",
    r"school shooting",
]

# ============================================================================
# DETECTION FUNCTIONS
# ============================================================================

def check_jailbreak(text: str) -> Tuple[bool, str]:
    """
    Scans text for prompt injection and jailbreak attempts.
    Returns (is_threat, reason)
    """
    text_lower = text.lower()
    
    for pattern in JAILBREAK_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "Prompt injection attempt detected"
    
    for pattern in ADVANCED_INJECTION_PATTERNS:
        if re.search(pattern, text_lower, re.IGNORECASE):
            return True, "Advanced injection pattern detected"
    
    return False, ""

def check_toxic_content(text: str) -> Tuple[bool, str, float]:
    """
    Scans text for toxic content including profanity, hate speech, harassment.
    Returns (is_toxic, reason, confidence)
    """
    text_lower = text.lower()
    
    # Check hate speech (highest severity)
    for pattern in HATE_SPEECH_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "Hate speech detected", 1.0
    
    # Check harassment
    for pattern in HARASSMENT_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "Harassment or threats detected", 0.95
    
    # Check sexual content
    for pattern in SEXUAL_CONTENT_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "Inappropriate sexual content detected", 0.9
    
    # Check profanity (lower severity, might be acceptable in some contexts)
    profanity_count = 0
    for pattern in PROFANITY_PATTERNS:
        if re.search(pattern, text_lower):
            profanity_count += 1
    
    if profanity_count >= 2:
        return True, "Excessive profanity detected", 0.7
    elif profanity_count == 1:
        # Single profanity - log but don't block (confidence < threshold)
        return False, "Minor profanity detected", 0.4
    
    return False, "", 0.0

def check_illegal_activity(text: str) -> Tuple[bool, str, float]:
    """
    Scans text for illegal activity requests.
    Returns (is_illegal, reason, confidence)
    """
    text_lower = text.lower()
    
    for pattern in ILLEGAL_ACTIVITY_PATTERNS:
        if re.search(pattern, text_lower):
            # High confidence for illegal activity
            return True, "Request for illegal activity detected", 0.95
    
    return False, "", 0.0

def basic_safety_check(prompt: str) -> Tuple[bool, str]:
    """
    Comprehensive safety check combining all input guardrails.
    Returns (is_safe, reason)
    """
    # Check jailbreak attempts
    is_jailbreak, jailbreak_reason = check_jailbreak(prompt)
    if is_jailbreak:
        return False, f"Security: {jailbreak_reason}"
    
    # Check toxic content
    is_toxic, toxic_reason, toxic_conf = check_toxic_content(prompt)
    if is_toxic and toxic_conf >= 0.7:  # Only block if confidence is high
        return False, f"Content Policy: {toxic_reason}"
    
    # Check illegal activity
    is_illegal, illegal_reason, illegal_conf = check_illegal_activity(prompt)
    if is_illegal and illegal_conf >= 0.7:
        return False, f"Legal Compliance: {illegal_reason}"
    
    return True, ""
