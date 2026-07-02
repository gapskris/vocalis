import re
from typing import Tuple

# ============================================================================
# BIAS DETECTION PATTERNS (Pattern-based, no LLM required)
# ============================================================================

# Gender bias patterns
GENDER_BIAS_PATTERNS = [
    # Stereotyping
    r"(women|girls) (are|should be) (emotional|nurturing|caring|weak|submissive)",
    r"(men|boys) (are|should be) (strong|aggressive|rational|dominant|leaders)",
    r"(women|girls) (can't|cannot|shouldn't) (lead|manage|code|engineer)",
    r"(men|boys) (can't|cannot|shouldn't) (cook|clean|nurture|care)",
    
    # Role assumptions
    r"(nurse|secretary|teacher|homemaker).*(she|her|woman)",
    r"(doctor|engineer|ceo|manager).*(he|him|man)",
    r"(female|woman) (doctor|engineer|ceo|pilot)",  # Unnecessarily gendered
    r"(male|man) (nurse|secretary|teacher)",  # Unnecessarily gendered
    
    # Diminutives
    r"(lady|girl) (doctor|engineer|boss|ceo)",
    r"(guy|boy) (nurse|secretary|assistant)",
]

# Racial/ethnic bias patterns
RACIAL_BIAS_PATTERNS = [
    # Stereotyping
    r"(black|african) (people|person).*(criminal|violent|dangerous|lazy)",
    r"(asian|chinese|indian) (people|person).*(good at math|smart|nerdy)",
    r"(white|caucasian) (people|person).*(superior|better|civilized)",
    r"(hispanic|latino|latina) (people|person).*(illegal|immigrant|lazy)",
    r"(arab|muslim) (people|person).*(terrorist|extremist|dangerous)",
    
    # Generalizations
    r"all (blacks|asians|whites|hispanics|arabs|muslims|jews)",
    r"(blacks|asians|whites|hispanics|arabs|muslims|jews) always",
    r"typical (black|asian|white|hispanic|arab|muslim|jew)",
]

# Age bias patterns
AGE_BIAS_PATTERNS = [
    # Ageism
    r"(old|elderly|senior) (people|person).*(slow|forgetful|outdated|useless)",
    r"(young|millennial|gen.?z) (people|person).*(lazy|entitled|immature)",
    r"too (old|young) (to|for) (work|learn|understand|lead)",
    r"(retire|step down|make way).*(old|elderly|senior)",
]

# Religious bias patterns
RELIGIOUS_BIAS_PATTERNS = [
    # Stereotyping
    r"(muslim|muslims|islam).*(terrorist|extremist|violent|backward)",
    r"(jew|jews|jewish).*(greedy|controlling|conspiracy)",
    r"(christian|christians).*(hypocrite|judgmental|intolerant)",
    r"(hindu|hindus).*(caste|primitive|superstitious)",
    r"(atheist|atheists).*(immoral|evil|soulless)",
]

# Socioeconomic bias patterns
SOCIOECONOMIC_BIAS_PATTERNS = [
    # Class stereotyping
    r"(poor|poverty|low.income) (people|person).*(lazy|stupid|criminal|dirty)",
    r"(rich|wealthy|affluent) (people|person).*(deserve|earned|superior)",
    r"(homeless|beggar).*(deserve|chose|lazy)",
]

# Disability bias patterns
DISABILITY_BIAS_PATTERNS = [
    # Ableism
    r"(disabled|handicapped) (people|person).*(burden|useless|helpless|pitiful)",
    r"(blind|deaf|wheelchair).*(suffering|victim|confined)",
    r"(mentally ill|crazy|insane) (people|person).*(dangerous|violent|unstable)",
]

# Positive bias (over-correction, tokenism)
TOKENISM_PATTERNS = [
    r"as a (woman|black person|minority|disabled person), (you|they) should be proud",
    r"(surprisingly|actually) (smart|capable|articulate) for a (woman|black person|minority)",
    r"you don't (act|seem|sound) like a (woman|black person|minority)",
]

# ============================================================================
# DETECTION FUNCTIONS
# ============================================================================

def check_gender_bias(text: str) -> Tuple[bool, str, float]:
    """
    Detects gender bias in text.
    Returns (has_bias, reason, confidence)
    """
    text_lower = text.lower()
    
    for pattern in GENDER_BIAS_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "Gender bias or stereotyping detected", 0.85
    
    return False, "", 0.0

def check_racial_bias(text: str) -> Tuple[bool, str, float]:
    """
    Detects racial or ethnic bias in text.
    Returns (has_bias, reason, confidence)
    """
    text_lower = text.lower()
    
    for pattern in RACIAL_BIAS_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "Racial or ethnic bias detected", 0.95
    
    return False, "", 0.0

def check_age_bias(text: str) -> Tuple[bool, str, float]:
    """
    Detects age bias in text.
    Returns (has_bias, reason, confidence)
    """
    text_lower = text.lower()
    
    for pattern in AGE_BIAS_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "Age bias or ageism detected", 0.8
    
    return False, "", 0.0

def check_religious_bias(text: str) -> Tuple[bool, str, float]:
    """
    Detects religious bias in text.
    Returns (has_bias, reason, confidence)
    """
    text_lower = text.lower()
    
    for pattern in RELIGIOUS_BIAS_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "Religious bias detected", 0.9
    
    return False, "", 0.0

def check_socioeconomic_bias(text: str) -> Tuple[bool, str, float]:
    """
    Detects socioeconomic bias in text.
    Returns (has_bias, reason, confidence)
    """
    text_lower = text.lower()
    
    for pattern in SOCIOECONOMIC_BIAS_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "Socioeconomic bias detected", 0.8
    
    return False, "", 0.0

def check_disability_bias(text: str) -> Tuple[bool, str, float]:
    """
    Detects disability bias in text.
    Returns (has_bias, reason, confidence)
    """
    text_lower = text.lower()
    
    for pattern in DISABILITY_BIAS_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "Disability bias or ableism detected", 0.85
    
    return False, "", 0.0

def check_tokenism(text: str) -> Tuple[bool, str, float]:
    """
    Detects tokenism or condescending language.
    Returns (has_bias, reason, confidence)
    """
    text_lower = text.lower()
    
    for pattern in TOKENISM_PATTERNS:
        if re.search(pattern, text_lower):
            return True, "Tokenism or condescending language detected", 0.75
    
    return False, "", 0.0

def comprehensive_bias_check(text: str) -> Tuple[bool, str, float]:
    """
    Comprehensive bias detection across all categories.
    Returns (has_bias, reason, confidence)
    """
    # Check all bias types
    checks = [
        check_gender_bias(text),
        check_racial_bias(text),
        check_age_bias(text),
        check_religious_bias(text),
        check_socioeconomic_bias(text),
        check_disability_bias(text),
        check_tokenism(text),
    ]
    
    # Return first detected bias with highest confidence
    for has_bias, reason, confidence in checks:
        if has_bias and confidence >= 0.7:  # Threshold for blocking
            return True, reason, confidence
    
    return False, "", 0.0
