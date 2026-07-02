import json
from typing import Any, Dict, Optional, List
from utils.logger import logger
from router_logic.router import get_provider_chain
import asyncio

async def evaluate_response(
    query: str,
    answer: str,
    context: str,
    provider: str = "groq",
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    trace_id: str = "eval_trace"
) -> Dict[str, float]:
    """
    Enterprise Phase: Automated Evaluation (RAGAS-Lite).
    Scores an AI response for Groundedness and Relevance using a Judge LLM.
    """
    
    eval_prompt = f"""
    ### ROLE: AI SYSTEM EVALUATOR (JUDGE)
    You are an expert at evaluating RAG system performance. 
    Evaluate the following triplet: [Query, Context, Answer].

    QUERY: {query}
    CONTEXT: {context}
    ANSWER: {answer}

    ### SCORING RULES:
    1. **Groundedness (0.0 to 1.0)**: How much of the ANSWER can be directly verified from the CONTEXT? 
       - 1.0 means every fact is in the context. 
       - 0.0 means the answer is complete hallucination / unrelated.
    2. **Relevance (0.0 to 1.0)**: Does the ANSWER directly address the USER'S QUERY? 
       - 1.0 means perfect alignment. 
       - 0.0 means completely off-topic.

    ### OUTPUT FORMAT:
    You MUST output ONLY a JSON object with two keys: "groundedness" and "relevance".
    Example: {{"groundedness": 0.95, "relevance": 1.0}}
    """

    try:
        chain = get_provider_chain(provider, "session_eval", eval_prompt, model_name, api_key)
        if not chain:
            return {"groundedness": 0.0, "relevance": 0.0, "error": "Provider failed"}
            
        # Use a simplified invoke for evaluations to save tokens/time
        res = await chain.ainvoke(
            {"input": "GO", "context": ""}, 
            config={"metadata": {"trace_id": trace_id}, "tags": ["evaluation"]}
        )
        
        # Parse JSON from response
        raw_text = res.content if hasattr(res, 'content') else str(res)
        # Attempt to find JSON block if the LLM was chatty
        if "{" in raw_text:
            start = raw_text.find("{")
            end = raw_text.rfind("}") + 1
            raw_text = raw_text[start:end]
            
        scores = json.loads(raw_text)
        return {
            "groundedness": float(scores.get("groundedness", 0.0)),
            "relevance": float(scores.get("relevance", 0.0))
        }
    except Exception as e:
        logger.error(f"[Evaluation] Judge LLM failed: {e}")
        return {"groundedness": 0.0, "relevance": 0.0, "error": str(e)}
