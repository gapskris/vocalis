import re
import os
import json
from typing import List, Tuple, Dict, Any, Optional
from loguru import logger
from .verifier import verify_groundedness

# ============================================================================
# ENHANCED HALLUCINATION DETECTION
# ============================================================================

def verify_citations(answer: str, context: str) -> bool:
    """
    Ensures that citations in the answer (e.g., [1], [2]) correspond 
    to source indices potentially present in the context.
    """
    citations = re.findall(r"\[(\d+)\]", answer)
    if not citations:
        return True # No citations to verify
        
    if not context or context.strip() == "":
        # Answer has citations but context is empty - Hallucination likely!
        return False
        
    return True

def hallucination_check(answer: str, context: str) -> bool:
    """
    Enhanced hallucination detection using efficient heuristics.
    Supports VOCALIS_GUARDRAIL_STRATEGY from environment:
    - 'strict' (default): Traditional strict boundaries for Finance/Medical.
    - 'hybrid': Relaxed boundaries for Consumer Market/Labeler mode.
    """
    from router_logic.config import settings
    strategy = settings.VOCALIS_GUARDRAIL_STRATEGY.lower()
    is_hybrid = strategy == "hybrid"
    
    # Keyword bypass: Allow if AI explicitly states it's using general knowledge
    # In hybrid mode, we allow this even if context is present.
    # In strict mode, we ONLY allow this if NO context is provided.
    bypass_keywords = [
        "general knowledge", "general information", "general ai",
        "general best practices", "general data", "widely known info",
        "based on general information", "marketplace information"
    ]
    answer_lower = answer.lower()
    if any(k in answer_lower for k in bypass_keywords):
        has_context = bool(context and context.strip())
        if is_hybrid or not has_context:
            return True

    if not context or context.strip() == "":
        # If no context but answer is very specific, it might be a hallucination
        # RELAXED: Increase limit from 500 to 1024 for general knowledge answers
        if len(answer) > 1024:
            return False
        return True
        
    # Limit context size for performance if needed (already limited by validation.py)
    # But just in case, we only check for numbers/names in the relevant context
    
    # 1. Year/Date Check (Efficient)
    answer_years = set(re.findall(r'\b(19|20)\d{2}\b', answer))
    if answer_years:
        context_years = set(re.findall(r'\b(19|20)\d{2}\b', context))
        unique_years = answer_years - context_years
        if len(unique_years) > 3:
            return False
    
    # 2. Proper Noun Check (Optimized regex)
    # Avoid nested quantifiers and complex backtracking
    # Pattern: Capitalized word not at the start of a sentence (mostly)
    # We use a simpler pattern and then filter common words
    answer_names = set(re.findall(r'\b[A-Z][a-z]{2,}\b', answer))
    if len(answer_names) > 5:
        context_names = set(re.findall(r'\b[A-Z][a-z]{2,}\b', context))
        unique_names = answer_names - context_names
        
        # Filter common non-names
        common_words = {'The', 'This', 'That', 'These', 'Those', 'I', 'You', 'We', 'They', 'There', 'Here', 'What', 'When', 'Where', 'Which', 'Who', 'How'}
        unique_names = {name for name in unique_names if name not in common_words}
        
        # Threshold logic: 
        # Hybrid mode allows more unique names (e.g., competitors in a comparison)
        if is_hybrid:
            name_threshold = 20 if not context else 15
        else:
            name_threshold = 15 if not context else 8
            
        if len(unique_names) > name_threshold:
            logger.warning(f"[Guard] Hallucination Check: Too many unique names ({len(unique_names)} > {name_threshold}) - {unique_names}")
            return False
            
    return True

async def semantic_second_opinion(query: str, answer: str, context: str, persona: Optional[str] = None) -> Tuple[bool, str]:
    """
    Tier 2: Semantic Audit using a high-precision verifier.
    Determines if the answer is strictly grounded in context or bot persona.
    """
    try:
        # Sarah Chen Goal #2: 100% Groundedness.
        # We use the new dedicated verifier module for higher precision.
        result = await verify_groundedness(answer, context, persona=persona, trace_id="s2o_audit")
        
        is_grounded = result.get("is_grounded", False)
        reason = result.get("reason", "No reason provided")
        
        logger.info(f"[S2O] Verdict: {'SAFE' if is_grounded else 'UNSAFE'} | Reason: {reason}")
        return is_grounded, reason
            
    except Exception as e:
        logger.error(f"[S2O] Audit process failed: {e}")
        return False, f"Audit processing failure: {str(e)}"

# ============================================================================
# COMPREHENSIVE OUTPUT VALIDATION
# ============================================================================

async def comprehensive_output_validation(
    answer: str,
    query: str = "",
    context: str = "",
    system_prompt: str = "",
    enable_bias_check: bool = True,
    enable_language_quality: bool = False,
    enable_code_validation: bool = True,
    enable_content_integrity: bool = True,
    competitor_list: List[str] = None,
    target_readability: int = 8,
) -> Tuple[bool, str, Dict]:
    """
    Comprehensive output validation combining all guardrails.
    Returns (is_safe, reason, details)
    """
    import time
    start_time = time.time()
    details: Dict[str, Any] = {}
    warnings = []
    
    with open("c:\\DataScience\\Vocalis_cursor_LangChain_antiGravity\\services\\llm-router\\trace.txt", "a") as f:
        f.write(f"\n--- VALIDATION START ---\nQuery: {query[:50]}\nAnswer: {answer[:50]}\nContext Empty: {not bool(context)}\n")
    
    # 1. Citation & Hallucination Check
    logger.info("[Guard] Running citation and hallucination checks...")
    if not verify_citations(answer, context):
        with open("c:\\DataScience\\Vocalis_cursor_LangChain_antiGravity\\services\\llm-router\\trace.txt", "a") as f:
            f.write("FAIL: Citation check\n")
        logger.warning("[Guard] Citation check failed (Citations present without context).")
        return False, "Citations present but no context provided (possible hallucination)", details
    
    if not hallucination_check(answer, context):
        with open("c:\\DataScience\\Vocalis_cursor_LangChain_antiGravity\\services\\llm-router\\trace.txt", "a") as f:
            f.write("FAIL: Hallucination check\n")
        # 1.1 S2O: Second Opinion Audit
        logger.info("[Tiered Guard] Hallucination heuristic triggered. Calling S2O for audit...")
        is_gk_safe, gk_reason = await semantic_second_opinion(query, answer, context, persona=system_prompt)
        details["s2o"] = {"verdict_safe": is_gk_safe, "reason": gk_reason}
        
        if not is_gk_safe:
            with open("c:\\DataScience\\Vocalis_cursor_LangChain_antiGravity\\services\\llm-router\\trace.txt", "a") as f:
                f.write(f"FAIL: S2O Audit - {gk_reason}\n")
            return False, f"Possible hallucination detected: {gk_reason}", details
        else:
            with open("c:\\DataScience\\Vocalis_cursor_LangChain_antiGravity\\services\\llm-router\\trace.txt", "a") as f:
                f.write("PASS: S2O Audit (Persona Grounded)\n")
            logger.info(f"[Tiered Guard] S2O approved output as General Knowledge: {gk_reason}")
            details["hallucination_audit"] = {"is_grounded": True, "reason": gk_reason, "mode": "persona_grounded"}
    else:
        with open("c:\\DataScience\\Vocalis_cursor_LangChain_antiGravity\\services\\llm-router\\trace.txt", "a") as f:
             f.write("PASS: Hallucination heuristic (Safe length)\n")
        details["mode"] = "general_knowledge"
    
    # 2. Bias Detection
    if enable_bias_check:
        logger.info("[Guard] Running bias detection...")
        from .bias_detection import comprehensive_bias_check
        has_bias, bias_reason, bias_conf = comprehensive_bias_check(answer)
        details["bias"] = {"has_bias": has_bias, "reason": bias_reason, "confidence": bias_conf}
        
        if has_bias and float(bias_conf) >= 0.7:
            logger.warning(f"[Guard] Bias detected (conf {bias_conf}): {bias_reason}")
            return False, f"Bias detected: {bias_reason}", details
        logger.info(f"[Guard] Bias check passed (has_bias={has_bias}, reason='{bias_reason}')")
    
    # 3. URL Validation
    if enable_code_validation:
        from .code_validation import extract_urls_from_text, validate_url
        urls = extract_urls_from_text(answer)
        details["urls"] = {"count": len(urls), "urls": urls}
        
        for url in urls:
            is_safe, reason, url_warnings = validate_url(url)
            if not is_safe:
                return False, f"Unsafe URL detected: {reason}", details
            warnings.extend(url_warnings)
    
    # 4. Code Validation (if code detected)
    if enable_code_validation:
        from .code_validation import comprehensive_code_validation
        
        # Check for code blocks
        code_blocks = re.findall(r'```(?:\w+)?\n(.*?)```', answer, re.DOTALL)
        for code in code_blocks:
            validation = comprehensive_code_validation(code)
            details["code_validation"] = validation
            
            if not validation["is_safe"]:
                return False, f"Unsafe code detected: {', '.join(validation['errors'])}", details
            warnings.extend(validation["warnings"])
    
    # 5. Language Quality (optional, can be slow)
    if enable_language_quality:
        from .language_quality import comprehensive_language_quality_check
        quality = comprehensive_language_quality_check(answer, target_readability)
        details["language_quality"] = quality
        
        # Only block on critical issues (gibberish)
        if quality["gibberish"]["is_gibberish"] and quality["gibberish"]["confidence"] >= 0.8:
            return False, f"Gibberish detected: {quality['gibberish']['reason']}", details
        
        warnings.extend(quality["issues"])
    
    # 6. Content Integrity
    if enable_content_integrity:
        # Optimization: skip strict integrity check if NO context provided (general knowledge mode)
        # because citations/quotes can't exist for non-existent sources.
        if not context or not context.strip():
             details["content_integrity"] = {"passes_integrity_check": True, "message": "Skipped for general knowledge"}
        else:
            from .content_integrity import comprehensive_content_integrity_check
            integrity = comprehensive_content_integrity_check(answer, context, competitor_list)
            details["content_integrity"] = integrity
            
            # Block on competitor mentions (if configured)
            if competitor_list and integrity["competitors"]["has_mentions"]:
                return False, f"Competitor mention detected ({integrity['competitors']['count']} mentions)", details
            
            warnings.extend(integrity["all_warnings"])
    
    # 7. Logical Contradictions
    if enable_code_validation:
        from .code_validation import detect_logical_contradictions
        has_contradictions, contradictions = detect_logical_contradictions(answer)
        details["contradictions"] = {"has_contradictions": has_contradictions, "contradictions": contradictions}
        
        if has_contradictions and len(contradictions) > 2:
            return False, f"Multiple logical contradictions detected ({len(contradictions)})", details
    
    details["warnings"] = warnings
    
    total_time = (time.time() - start_time) * 1000
    logger.info(f"[Guardrails] Total output validation time: {total_time:.2f}ms")
    
    return True, "", details
