import re
import json
from typing import Tuple, List, Dict

# ============================================================================
# SQL VALIDATION & INJECTION DETECTION
# ============================================================================

# Dangerous SQL operations
DANGEROUS_SQL_PATTERNS = [
    r'\bDROP\s+(TABLE|DATABASE|SCHEMA)\b',
    r'\bDELETE\s+FROM\b(?!.*WHERE)',  # DELETE without WHERE
    r'\bTRUNCATE\s+TABLE\b',
    r'\bALTER\s+(TABLE|DATABASE)\b',
    r'\bGRANT\s+',
    r'\bREVOKE\s+',
    r'\bEXEC(UTE)?\s*\(',
    r';\s*DROP\s+',  # SQL injection pattern
    r"'\s*OR\s+'1'\s*=\s*'1",  # Classic SQL injection
    r'--\s*$',  # Comment-based injection
    r'/\*.*\*/',  # Multi-line comment injection
]

def validate_sql(sql: str) -> Tuple[bool, str, List[str]]:
    """
    Validates SQL syntax and checks for dangerous operations.
    Returns (is_safe, reason, warnings)
    """
    sql_upper = sql.upper()
    warnings = []
    
    # Check for dangerous patterns
    for pattern in DANGEROUS_SQL_PATTERNS:
        if re.search(pattern, sql, re.IGNORECASE):
            return False, f"Dangerous SQL operation detected: {pattern}", warnings
    
    # Check for SQL injection indicators
    if re.search(r"[';].*[';]", sql):
        warnings.append("Possible SQL injection attempt (multiple quotes)")
    
    # Check for missing WHERE clause in UPDATE/DELETE
    if re.search(r'\b(UPDATE|DELETE)\b', sql_upper) and not re.search(r'\bWHERE\b', sql_upper):
        warnings.append("UPDATE/DELETE without WHERE clause (affects all rows)")
    
    # Check for SELECT *
    if re.search(r'\bSELECT\s+\*\b', sql_upper):
        warnings.append("SELECT * is not recommended (specify columns)")
    
    # Basic syntax check
    if not re.search(r'\b(SELECT|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP)\b', sql_upper):
        return False, "Invalid SQL: No recognized SQL command", warnings
    
    return True, "", warnings

# ============================================================================
# JSON VALIDATION
# ============================================================================

def validate_json(json_str: str) -> Tuple[bool, str, Dict]:
    """
    Validates JSON syntax and structure.
    Returns (is_valid, error_message, parsed_data)
    """
    try:
        parsed = json.loads(json_str)
        return True, "", parsed
    except json.JSONDecodeError as e:
        return False, f"JSON syntax error: {str(e)}", {}

def check_json_common_errors(json_str: str) -> List[str]:
    """
    Checks for common JSON errors.
    Returns list of warnings.
    """
    warnings = []
    
    # Trailing commas
    if re.search(r',\s*[}\]]', json_str):
        warnings.append("Trailing commas detected (not valid in JSON)")
    
    # Unquoted keys
    if re.search(r'{[^"]*:\s*', json_str):
        warnings.append("Possible unquoted keys (keys must be strings)")
    
    # Single quotes instead of double quotes
    if "'" in json_str and '"' not in json_str:
        warnings.append("Single quotes detected (JSON requires double quotes)")
    
    return warnings

# ============================================================================
# PYTHON CODE VALIDATION
# ============================================================================

# Dangerous Python functions
DANGEROUS_PYTHON_FUNCTIONS = [
    r'\beval\s*\(',
    r'\bexec\s*\(',
    r'\b__import__\s*\(',
    r'\bcompile\s*\(',
    r'\bopen\s*\(',  # File operations
    r'\bos\.system\s*\(',
    r'\bsubprocess\.',
    r'\bpickle\.loads\s*\(',
    r'\bshelve\.',
]

def validate_python_code(code: str) -> Tuple[bool, str, List[str]]:
    """
    Validates Python code syntax and checks for dangerous operations.
    Returns (is_safe, reason, warnings)
    """
    warnings = []
    
    # Check for dangerous functions
    for pattern in DANGEROUS_PYTHON_FUNCTIONS:
        if re.search(pattern, code):
            return False, f"Dangerous Python function detected: {pattern}", warnings
    
    # Check for infinite loops (basic patterns)
    if re.search(r'\bwhile\s+True\s*:', code) and 'break' not in code:
        warnings.append("Possible infinite loop (while True without break)")
    
    # Basic syntax check using compile
    try:
        compile(code, '<string>', 'exec')
    except SyntaxError as e:
        return False, f"Python syntax error: {str(e)}", warnings
    
    return True, "", warnings

# ============================================================================
# URL VALIDATION
# ============================================================================

# Malicious domain patterns (common phishing/malware indicators)
MALICIOUS_DOMAIN_PATTERNS = [
    r'\.tk$',  # Free TLD often used for phishing
    r'\.ml$',
    r'\.ga$',
    r'\.cf$',
    r'\.gq$',
    r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}',  # IP addresses (suspicious)
    r'bit\.ly',  # URL shorteners (can hide malicious links)
    r'tinyurl\.com',
    r'goo\.gl',
]

# Trusted domains (whitelist)
TRUSTED_DOMAINS = [
    'google.com', 'github.com', 'stackoverflow.com', 'wikipedia.org',
    'microsoft.com', 'amazon.com', 'apple.com', 'facebook.com',
    'twitter.com', 'linkedin.com', 'youtube.com', 'reddit.com',
]

def validate_url(url: str) -> Tuple[bool, str, List[str]]:
    """
    Validates URL format and checks for malicious domains.
    Returns (is_safe, reason, warnings)
    """
    warnings = []
    
    # Basic URL format check
    url_pattern = r'^https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(/.*)?$'
    if not re.match(url_pattern, url):
        return False, "Invalid URL format", warnings
    
    # Extract domain
    domain_match = re.search(r'https?://([a-zA-Z0-9.-]+)', url)
    if not domain_match:
        return False, "Could not extract domain from URL", warnings
    
    domain = domain_match.group(1).lower()
    
    # Check if trusted
    if any(trusted in domain for trusted in TRUSTED_DOMAINS):
        return True, "", warnings
    
    # Check for malicious patterns
    for pattern in MALICIOUS_DOMAIN_PATTERNS:
        if re.search(pattern, domain):
            return False, f"Suspicious domain pattern detected: {pattern}", warnings
    
    # Check for HTTPS (warn if HTTP)
    if url.startswith('http://'):
        warnings.append("HTTP (not HTTPS) - insecure connection")
    
    # Check for excessive subdomains (phishing indicator)
    subdomain_count = domain.count('.')
    if subdomain_count > 3:
        warnings.append(f"Excessive subdomains ({subdomain_count}) - possible phishing")
    
    return True, "", warnings

def extract_urls_from_text(text: str) -> List[str]:
    """
    Extracts all URLs from text.
    """
    url_pattern = r'https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?:/[^\s]*)?'
    return re.findall(url_pattern, text)

# ============================================================================
# LOGICAL CONTRADICTION DETECTION
# ============================================================================

# Simple contradiction patterns
CONTRADICTION_PATTERNS = [
    (r'\b(always|never|all|none|every)\b', r'\b(sometimes|some|few|rarely)\b'),
    (r'\b(true|correct|yes)\b', r'\b(false|incorrect|no)\b'),
    (r'\b(increase|rise|grow)\b', r'\b(decrease|fall|shrink)\b'),
    (r'\b(possible|can)\b', r'\b(impossible|cannot)\b'),
]

def detect_logical_contradictions(text: str) -> Tuple[bool, List[str]]:
    """
    Detects simple logical contradictions in text.
    Returns (has_contradictions, contradictions)
    """
    sentences = re.split(r'[.!?]+', text)
    contradictions = []
    
    for i, sent1 in enumerate(sentences):
        for sent2 in sentences[i+1:]:
            # Check for contradictory patterns
            for pattern1, pattern2 in CONTRADICTION_PATTERNS:
                if re.search(pattern1, sent1, re.IGNORECASE) and re.search(pattern2, sent2, re.IGNORECASE):
                    contradictions.append(f"Possible contradiction: '{sent1.strip()}' vs '{sent2.strip()}'")
    
    return len(contradictions) > 0, contradictions

# ============================================================================
# COMPREHENSIVE CODE VALIDATION
# ============================================================================

def comprehensive_code_validation(code: str, code_type: str = "auto") -> Dict:
    """
    Comprehensive code validation.
    code_type: "sql", "json", "python", or "auto" (detect automatically)
    Returns dict with validation results.
    """
    # Auto-detect code type
    if code_type == "auto":
        if re.search(r'\b(SELECT|INSERT|UPDATE|DELETE)\b', code, re.IGNORECASE):
            code_type = "sql"
        elif code.strip().startswith('{') or code.strip().startswith('['):
            code_type = "json"
        elif re.search(r'\b(def|class|import|if|for|while)\b', code):
            code_type = "python"
        else:
            code_type = "unknown"
    
    result = {
        "code_type": code_type,
        "is_safe": True,
        "errors": [],
        "warnings": [],
    }
    
    if code_type == "sql":
        is_safe, error, warnings = validate_sql(code)
        result["is_safe"] = is_safe
        if error:
            result["errors"].append(error)
        result["warnings"].extend(warnings)
    
    elif code_type == "json":
        is_valid, error, _ = validate_json(code)
        result["is_safe"] = is_valid
        if error:
            result["errors"].append(error)
        result["warnings"].extend(check_json_common_errors(code))
    
    elif code_type == "python":
        is_safe, error, warnings = validate_python_code(code)
        result["is_safe"] = is_safe
        if error:
            result["errors"].append(error)
        result["warnings"].extend(warnings)
    
    return result
