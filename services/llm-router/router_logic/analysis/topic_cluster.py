from loguru import logger
import json
from typing import Optional
from router_logic.circuit import registry as circuit_registry

async def analyze_topics(transcripts: list[str], provider: Optional[str] = None, model_name: Optional[str] = None, api_key: Optional[str] = None, trace_id: str = "internal_topics") -> dict:
    """
    Summarizes multiple transcripts into a topic summary, top issues, and knowledge gaps.
    """
    # Phase 68: Use centralized resilient fallback
    from router_logic.router import invoke_with_fallback
    from langchain_core.messages import HumanMessage, SystemMessage
    
    if not transcripts:
         return {
            "summary": "No interactions to summarize.",
            "top_issues": [],
            "gap_analysis": "No data to analyze."
         }
         
    # Combine transcripts (truncate to avoid 413 "Payload Too Large" errors)
    # 15,000 characters is a safe limit for most Groq models
    combined_text = "\n\n---\n\n".join(transcripts)
    if len(combined_text) > 15000:
        logger.warning(f"Truncating transcripts for analysis ({len(combined_text)} -> 15000 chars)")
        combined_text = combined_text[:15000] + "\n\n[TRUNCATED FOR ANALYSIS...]"
    
    prompt = f"""
    You are an AI platform analyst. Review the following conversation transcripts between users and an AI Bot.
    
    Transcripts:
    {combined_text}
    
    Task:
    Analyze these conversations and provide a JSON report with exactly these three keys:
    1. "summary": A 1-2 sentence high-level summary of what users are asking about.
    2. "top_issues": A JSON list of 3 to 5 strings, representing the most common specific questions or issues.
    3. "gap_analysis": A 1-2 sentence analysis recommending what new knowledge or documents should be given to the bot, based on questions it struggled to answer or couldn't answer fully. If there are no gaps, say "The bot successfully handled all queries."
    
    Format the output as valid JSON. ONLY output the JSON object, nothing else.
    """
    
    logger.info(f"Analyzing topics for {len(transcripts)} transcripts...")
    
    try:
        system_prompt = (
            "You are an AI platform analyst. Review the provided conversation transcripts. "
            "Analyze and provide a JSON report with: 'summary', 'top_issues', and 'gap_analysis'."
        )
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=prompt)
        ]
        
        response, provider_used = await invoke_with_fallback(
            messages, 
            provider_name=provider,
            max_tokens=500,
            trace_id=trace_id,
            api_key=api_key
        )
        
        raw_text = response.content.strip()
        
        # NFR-MAINT-005: Robust JSON extraction via regex
        import re
        # Find first '{' and last '}'
        json_match = re.search(r'(\{.*\})', raw_text, re.DOTALL)
        
        if json_match:
            try:
                data = json.loads(json_match.group(1))
            except json.JSONDecodeError as je:
                logger.error(f"Regex matched but JSON load failed: {je}")
                logger.debug(f"Regex match content: {json_match.group(1)}")
                raise je
        else:
            logger.error(f"No JSON object found in response for topic analysis. Raw: {raw_text[:200]}...")
            raise ValueError("LLM response did not contain a valid JSON object.")
        
        return {
            "summary": data.get("summary", "Topic analysis completed."),
            "top_issues": data.get("top_issues", []),
            "gap_analysis": data.get("gap_analysis", "No gap analysis available.")
        }
    except Exception as e:
        logger.error(f"Topic analysis failed: {e}")
        # Identify which provider failed
        try:
            if 'provider_used' in locals() and provider_used:
                circuit_registry.get_circuit(provider_used).report_failure()
        except: pass
        # Log more detail for debugging
        if 'raw_text' in locals():
            logger.debug(f"Raw LLM response: {raw_text}")
            
        return {
            "summary": "Failed to analyze topics.",
            "top_issues": [],
            "gap_analysis": f"Error: {str(e)}"
        }
