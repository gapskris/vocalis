from loguru import logger
from typing import Optional
from router_logic.circuit import registry as circuit_registry

async def analyze_sentiment(transcript: str, provider: Optional[str] = None, model_name: Optional[str] = None, api_key: Optional[str] = None, trace_id: str = "internal_sentiment") -> str:
    """
    Sarah Chen Goal #2: Categorize conversation sentiment.
    Uses a cheap/fast model to avoid slowing down analytics.
    """
    if not transcript or len(transcript.strip()) < 5:
        return "Neutral"

    # 1. Heuristic Pre-Checks (Fast Path)
    # Check for obvious positive signals to force 'Satisfied'
    transcript_lower = transcript.lower()
    positive_signals = ["thank", "helpful", "good job", "great", "excellent", "appreciate"]
    if any(sig in transcript_lower for sig in positive_signals):
        # Double check it's not "not helpful"
        if "not helpful" not in transcript_lower:
            return "Satisfied"
            
    # Check for simple greetings or short queries -> Neutral
    # If transcript is short (< 50 chars) and no explicit anger words
    anger_signals = ["angry", "frustrated", "useless", "stupid", "bad", "terrible", "hate", "refund"]
    if len(transcript) < 100 and not any(sig in transcript_lower for sig in anger_signals):
        return "Neutral"

    try:
        # We use a very strict prompt for consistent output
        system_prompt = (
            "You are a sentiment analysis expert. "
            "Analyze the provided chat transcript between a User and an AI Assistant. "
            "Determine the overall customer satisfaction level. "
            "Rules:\n"
            "1. 'Satisfied': Explicit praise, thanks, or expression of help received.\n"
            "2. 'Frustrated': Explicit anger, complaints, insults, or repetition causing annoyance.\n"
            "3. 'Neutral': Greetings, facts, simple questions, or polite exchanges without strong emotion. MOST conversations are Neutral.\n"
            "Output EXACTLY ONE of these words: Satisfied, Neutral, Frustrated. "
            "Do not provide explanations."
        )

        from router_logic.router import invoke_with_fallback
        from langchain_core.messages import HumanMessage, SystemMessage
        
        # Shift: Define messages for the auditor to avoid NameError
        # System instructions are CRITICAL for categorical output
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=transcript)
        ]
        
        response, provider_used = await invoke_with_fallback(
            messages,
            provider_name=provider,
            max_tokens=10,
            temperature=0,
            trace_id=trace_id,
            api_key=api_key
        )
        sentiment = response.content.strip().title()
        
        # Validation
        if "Satisfied" in sentiment: return "Satisfied"
        if "Frustrated" in sentiment: return "Frustrated"
        if "Neutral" in sentiment: return "Neutral"
        
        return "Neutral"
        
    except Exception as e:
        logger.error(f"Sentiment Analysis failed: {e}")
        # Identify which provider failed
        try:
            # Note: provider_used might not be defined if get_system_llm_with_fallback failed
            if 'provider_used' in locals() and provider_used:
                circuit_registry.get_circuit(provider_used).report_failure()
        except: pass
        return "Neutral"
