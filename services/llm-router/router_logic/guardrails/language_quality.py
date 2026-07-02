import re
from typing import Tuple, List, Dict
from collections import Counter

# ============================================================================
# READABILITY SCORING (Free, no external API)
# ============================================================================

def flesch_reading_ease(text: str) -> float:
    """
    Calculates Flesch Reading Ease score.
    90-100: Very Easy (5th grade)
    60-70: Standard (8th-9th grade)
    0-30: Very Difficult (college graduate)
    """
    sentences = len(re.findall(r'[.!?]+', text))
    words = len(text.split())
    syllables = count_syllables(text)
    
    if sentences == 0 or words == 0:
        return 0.0
    
    score = 206.835 - 1.015 * (words / sentences) - 84.6 * (syllables / words)
    return max(0, min(100, score))

def flesch_kincaid_grade(text: str) -> float:
    """
    Calculates Flesch-Kincaid Grade Level.
    Returns the US grade level required to understand the text.
    """
    sentences = len(re.findall(r'[.!?]+', text))
    words = len(text.split())
    syllables = count_syllables(text)
    
    if sentences == 0 or words == 0:
        return 0.0
    
    grade = 0.39 * (words / sentences) + 11.8 * (syllables / words) - 15.59
    return max(0, grade)

def count_syllables(text: str) -> int:
    """
    Estimates syllable count (simple heuristic).
    """
    text = text.lower()
    words = text.split()
    syllable_count = 0
    
    for word in words:
        word = re.sub(r'[^a-z]', '', word)
        if len(word) == 0:
            continue
        
        # Count vowel groups
        vowels = re.findall(r'[aeiouy]+', word)
        syllable_count += len(vowels)
        
        # Adjust for silent 'e'
        if word.endswith('e'):
            syllable_count -= 1
        
        # Minimum 1 syllable per word
        if syllable_count == 0:
            syllable_count = 1
    
    return syllable_count

def smog_index(text: str) -> float:
    """
    Calculates SMOG (Simple Measure of Gobbledygook) Index.
    Estimates years of education needed to understand text.
    """
    sentences = len(re.findall(r'[.!?]+', text))
    if sentences < 3:
        return 0.0
    
    # Count polysyllabic words (3+ syllables)
    words = text.split()
    polysyllabic_count = sum(1 for word in words if count_syllables(word) >= 3)
    
    smog = 1.0430 * ((polysyllabic_count * 30 / sentences) ** 0.5) + 3.1291
    return max(0, smog)

# ============================================================================
# CLARITY & STRUCTURE ANALYSIS
# ============================================================================

def analyze_sentence_length(text: str) -> Dict[str, float]:
    """
    Analyzes sentence length distribution.
    Returns average, max, and variance.
    """
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    
    if not sentences:
        return {"average": 0, "max": 0, "variance": 0}
    
    lengths = [len(s.split()) for s in sentences]
    avg_length = sum(lengths) / len(lengths)
    max_length = max(lengths)
    variance = sum((l - avg_length) ** 2 for l in lengths) / len(lengths)
    
    return {
        "average": avg_length,
        "max": max_length,
        "variance": variance
    }

def detect_passive_voice(text: str) -> Tuple[int, float]:
    """
    Detects passive voice usage.
    Returns (count, percentage)
    """
    # Simple passive voice detection (be + past participle)
    passive_patterns = [
        r'\b(is|are|was|were|be|been|being)\s+\w+ed\b',
        r'\b(is|are|was|were|be|been|being)\s+\w+en\b',
    ]
    
    passive_count = 0
    for pattern in passive_patterns:
        passive_count += len(re.findall(pattern, text, re.IGNORECASE))
    
    sentences = len(re.findall(r'[.!?]+', text))
    percentage = (passive_count / sentences * 100) if sentences > 0 else 0
    
    return passive_count, percentage

def measure_jargon_density(text: str) -> float:
    """
    Measures technical jargon density.
    Returns percentage of words that are likely jargon (3+ syllables, uncommon).
    """
    words = text.split()
    if not words:
        return 0.0
    
    # Simple heuristic: words with 4+ syllables are likely jargon
    jargon_count = sum(1 for word in words if count_syllables(word) >= 4)
    
    return (jargon_count / len(words)) * 100

# ============================================================================
# DUPLICATION DETECTION
# ============================================================================

def detect_duplication(text: str) -> Tuple[bool, List[str], float]:
    """
    Detects repeated sentences or phrases.
    Returns (has_duplication, duplicates, duplication_percentage)
    """
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip().lower() for s in sentences if s.strip()]
    
    if len(sentences) < 2:
        return False, [], 0.0
    
    # Count sentence occurrences
    sentence_counts = Counter(sentences)
    duplicates = [s for s, count in sentence_counts.items() if count > 1]
    
    # Calculate duplication percentage
    total_duplicated = sum(count - 1 for count in sentence_counts.values() if count > 1)
    duplication_pct = (total_duplicated / len(sentences)) * 100
    
    has_duplication = duplication_pct > 10  # Threshold: 10% duplication
    
    return has_duplication, duplicates, duplication_pct

def detect_repeated_phrases(text: str, min_words: int = 3) -> List[str]:
    """
    Detects repeated phrases (n-grams).
    Returns list of repeated phrases.
    """
    words = text.lower().split()
    if len(words) < min_words * 2:
        return []
    
    # Generate n-grams
    ngrams = []
    for i in range(len(words) - min_words + 1):
        ngram = ' '.join(words[i:i+min_words])
        ngrams.append(ngram)
    
    # Find duplicates
    ngram_counts = Counter(ngrams)
    repeated = [ngram for ngram, count in ngram_counts.items() if count > 1]
    
    return repeated

# ============================================================================
# GIBBERISH DETECTION
# ============================================================================

def detect_gibberish(text: str) -> Tuple[bool, str, float]:
    """
    Detects gibberish or nonsensical text.
    Returns (is_gibberish, reason, confidence)
    """
    # Check for excessive special characters
    special_char_ratio = len(re.findall(r'[^a-zA-Z0-9\s.,!?]', text)) / len(text) if text else 0
    if special_char_ratio > 0.3:
        return True, "Excessive special characters", 0.9
    
    # Check for random character sequences
    random_sequences = re.findall(r'[a-z]{15,}', text.lower())
    if random_sequences:
        return True, "Random character sequences detected", 0.85
    
    # Check for lack of vowels (consonant clusters)
    words = text.split()
    consonant_heavy = sum(1 for word in words if len(re.findall(r'[aeiou]', word.lower())) == 0)
    if len(words) > 0 and (consonant_heavy / len(words)) > 0.3:
        return True, "Excessive consonant clusters", 0.8
    
    # Check for repeated characters
    repeated_chars = re.findall(r'(.)\1{4,}', text)
    if repeated_chars:
        return True, "Excessive character repetition", 0.9
    
    return False, "", 0.0

# ============================================================================
# COMPREHENSIVE LANGUAGE QUALITY CHECK
# ============================================================================

def comprehensive_language_quality_check(text: str, target_grade_level: int = 8) -> Dict:
    """
    Comprehensive language quality analysis.
    Returns dict with all metrics and pass/fail status.
    """
    # Readability scores
    flesch_score = flesch_reading_ease(text)
    grade_level = flesch_kincaid_grade(text)
    smog = smog_index(text)
    
    # Clarity metrics
    sentence_stats = analyze_sentence_length(text)
    passive_count, passive_pct = detect_passive_voice(text)
    jargon_pct = measure_jargon_density(text)
    
    # Duplication
    has_dup, duplicates, dup_pct = detect_duplication(text)
    
    # Gibberish
    is_gibberish, gibberish_reason, gibberish_conf = detect_gibberish(text)
    
    # Quality assessment
    issues = []
    
    if grade_level > target_grade_level + 2:
        issues.append(f"Readability too difficult (grade {grade_level:.1f}, target {target_grade_level})")
    
    if sentence_stats["average"] > 25:
        issues.append(f"Sentences too long (avg {sentence_stats['average']:.1f} words)")
    
    if passive_pct > 20:
        issues.append(f"Excessive passive voice ({passive_pct:.1f}%)")
    
    if jargon_pct > 15:
        issues.append(f"Too much jargon ({jargon_pct:.1f}%)")
    
    if has_dup:
        issues.append(f"Content duplication detected ({dup_pct:.1f}%)")
    
    if is_gibberish:
        issues.append(f"Gibberish detected: {gibberish_reason}")
    
    return {
        "readability": {
            "flesch_score": flesch_score,
            "grade_level": grade_level,
            "smog_index": smog,
        },
        "clarity": {
            "avg_sentence_length": sentence_stats["average"],
            "max_sentence_length": sentence_stats["max"],
            "passive_voice_pct": passive_pct,
            "jargon_density": jargon_pct,
        },
        "duplication": {
            "has_duplication": has_dup,
            "duplication_pct": dup_pct,
            "duplicate_count": len(duplicates),
        },
        "gibberish": {
            "is_gibberish": is_gibberish,
            "reason": gibberish_reason,
            "confidence": gibberish_conf,
        },
        "issues": issues,
        "passes_quality_check": len(issues) == 0,
    }
