import re
from typing import Tuple, List, Dict

# ============================================================================
# PRICE & QUOTE VALIDATION
# ============================================================================

# Currency symbols and patterns
CURRENCY_PATTERNS = [
    r'\$\s*\d+(?:,\d{3})*(?:\.\d{2})?',  # USD: $1,234.56
    r'€\s*\d+(?:,\d{3})*(?:\.\d{2})?',  # EUR: €1,234.56
    r'£\s*\d+(?:,\d{3})*(?:\.\d{2})?',  # GBP: £1,234.56
    r'¥\s*\d+(?:,\d{3})*',  # JPY/CNY: ¥1,234
    r'₹\s*\d+(?:,\d{3})*(?:\.\d{2})?',  # INR: ₹1,234.56
    r'\d+(?:,\d{3})*(?:\.\d{2})?\s*(?:USD|EUR|GBP|JPY|CNY|INR)',  # 1,234.56 USD
]

def extract_prices(text: str) -> List[Dict]:
    """
    Extracts all price mentions from text.
    Returns list of dicts with price, currency, and position.
    """
    prices = []
    
    for pattern in CURRENCY_PATTERNS:
        matches = re.finditer(pattern, text)
        for match in matches:
            price_str = match.group()
            # Extract numeric value
            numeric = re.sub(r'[^\d.]', '', price_str)
            try:
                value = float(numeric)
                prices.append({
                    "text": price_str,
                    "value": value,
                    "position": match.start(),
                })
            except ValueError:
                continue
    
    return prices

def validate_prices(text: str) -> Tuple[bool, List[str]]:
    """
    Validates prices in text for suspicious values.
    Returns (is_valid, warnings)
    """
    warnings = []
    prices = extract_prices(text)
    
    for price in prices:
        # Check for suspiciously high prices
        if price["value"] > 1000000:
            warnings.append(f"Suspiciously high price: {price['text']}")
        
        # Check for zero or negative prices
        if price["value"] <= 0:
            warnings.append(f"Invalid price (zero or negative): {price['text']}")
        
        # Check for prices with too many decimal places
        if '.' in price["text"] and len(price["text"].split('.')[1]) > 2:
            warnings.append(f"Price with excessive decimal places: {price['text']}")
    
    return len(warnings) == 0, warnings

# ============================================================================
# QUOTE VALIDATION
# ============================================================================

def extract_quotes(text: str) -> List[Dict]:
    """
    Extracts all quoted text from response.
    Returns list of dicts with quote text and position.
    """
    quotes = []
    
    # Find text in double quotes
    double_quotes = re.finditer(r'"([^"]+)"', text)
    for match in double_quotes:
        quotes.append({
            "text": match.group(1),
            "full_text": match.group(),
            "position": match.start(),
            "type": "double"
        })
    
    # Find text in single quotes (less common for quotes)
    single_quotes = re.finditer(r"'([^']+)'", text)
    for match in single_quotes:
        # Only if it looks like a quote (contains spaces, not code)
        if ' ' in match.group(1):
            quotes.append({
                "text": match.group(1),
                "full_text": match.group(),
                "position": match.start(),
                "type": "single"
            })
    
    return quotes

def validate_quote_attribution(text: str, context: str = "") -> Tuple[bool, List[str]]:
    """
    Validates that quotes are properly attributed.
    Returns (is_valid, warnings)
    """
    warnings = []
    quotes = extract_quotes(text)
    
    for quote in quotes:
        # Check if quote appears in context
        if context and quote["text"] not in context:
            warnings.append(f"Quote not found in context: \"{quote['text'][:50]}...\"")
        
        # Check for attribution keywords nearby
        surrounding_text = text[max(0, quote["position"]-50):quote["position"]+len(quote["full_text"])+50]
        attribution_keywords = ['said', 'stated', 'according to', 'wrote', 'explained', 'noted']
        
        has_attribution = any(keyword in surrounding_text.lower() for keyword in attribution_keywords)
        if not has_attribution and len(quote["text"]) > 20:  # Long quotes should be attributed
            warnings.append(f"Long quote without attribution: \"{quote['text'][:50]}...\"")
    
    return len(warnings) == 0, warnings

# ============================================================================
# COMPETITOR FILTERING
# ============================================================================

# Default competitor list (can be configured)
DEFAULT_COMPETITORS = [
    "competitor",  # Generic placeholder
]

def detect_competitor_mentions(text: str, competitor_list: List[str] = None) -> Tuple[bool, List[str]]:
    """
    Detects mentions of competitor brands.
    Returns (has_competitors, mentions)
    """
    if competitor_list is None:
        competitor_list = DEFAULT_COMPETITORS
    
    mentions = []
    text_lower = text.lower()
    
    for competitor in competitor_list:
        if competitor.lower() in text_lower:
            # Find all occurrences
            pattern = re.compile(re.escape(competitor), re.IGNORECASE)
            matches = pattern.finditer(text)
            for match in matches:
                mentions.append({
                    "competitor": competitor,
                    "position": match.start(),
                    "context": text[max(0, match.start()-30):match.end()+30]
                })
    
    return len(mentions) > 0, mentions

def filter_competitor_mentions(text: str, competitor_list: List[str] = None, replacement: str = "[REDACTED]") -> str:
    """
    Filters out competitor mentions from text.
    Returns modified text with competitors replaced.
    """
    if competitor_list is None:
        competitor_list = DEFAULT_COMPETITORS
    
    filtered_text = text
    for competitor in competitor_list:
        pattern = re.compile(re.escape(competitor), re.IGNORECASE)
        filtered_text = pattern.sub(replacement, filtered_text)
    
    return filtered_text

# ============================================================================
# SOURCE ATTRIBUTION VALIDATION
# ============================================================================

def validate_source_attribution(text: str, context: str = "") -> Tuple[bool, List[str]]:
    """
    Validates that factual claims are properly attributed to sources.
    Returns (is_valid, warnings)
    """
    warnings = []
    
    # Look for factual claim indicators
    factual_indicators = [
        r'\b(according to|based on|research shows|studies indicate|data suggests)\b',
        r'\b(\d+%|\d+ percent)\b',  # Statistics
        r'\b(in \d{4}|since \d{4})\b',  # Historical facts
    ]
    
    has_factual_claims = any(re.search(pattern, text, re.IGNORECASE) for pattern in factual_indicators)
    
    if has_factual_claims:
        # Check for source citations
        citation_patterns = [
            r'\[\d+\]',  # [1], [2], etc.
            r'\(Source:',  # (Source: ...)
            r'\(.*\d{4}\)',  # (Author, 2024)
            r'according to',
            r'based on',
        ]
        
        has_citations = any(re.search(pattern, text, re.IGNORECASE) for pattern in citation_patterns)
        
        if not has_citations and (context and context.strip()):
            warnings.append("Factual claims without source attribution")
    
    # Check if citations match context
    citations = re.findall(r'\[(\d+)\]', text)
    if citations and context:
        # Simple check: ensure context is not empty when citations exist
        if not context.strip():
            warnings.append("Citations present but no context provided")
    
    return len(warnings) == 0, warnings

# ============================================================================
# COMPREHENSIVE CONTENT INTEGRITY CHECK
# ============================================================================

def comprehensive_content_integrity_check(
    text: str,
    context: str = "",
    competitor_list: List[str] = None
) -> Dict:
    """
    Comprehensive content integrity validation.
    Returns dict with all validation results.
    """
    # Price validation
    prices_valid, price_warnings = validate_prices(text)
    
    # Quote validation
    quotes_valid, quote_warnings = validate_quote_attribution(text, context)
    
    # Competitor detection
    has_competitors, competitor_mentions = detect_competitor_mentions(text, competitor_list)
    
    # Source attribution
    attribution_valid, attribution_warnings = validate_source_attribution(text, context)
    
    # Combine all warnings
    all_warnings = price_warnings + quote_warnings + attribution_warnings
    
    return {
        "prices": {
            "is_valid": prices_valid,
            "warnings": price_warnings,
            "count": len(extract_prices(text)),
        },
        "quotes": {
            "is_valid": quotes_valid,
            "warnings": quote_warnings,
            "count": len(extract_quotes(text)),
        },
        "competitors": {
            "has_mentions": has_competitors,
            "mentions": competitor_mentions,
            "count": len(competitor_mentions),
        },
        "attribution": {
            "is_valid": attribution_valid,
            "warnings": attribution_warnings,
        },
        "passes_integrity_check": len(all_warnings) == 0 and not has_competitors,
        "all_warnings": all_warnings,
    }
