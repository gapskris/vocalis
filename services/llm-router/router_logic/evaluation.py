from typing import Dict, Any, Tuple
from langchain_core.messages import HumanMessage, SystemMessage
from loguru import logger
import json

class JudgeEvaluator:
    """Institutional-Elite: Automated LLMOps Evaluator (Pillar 2).
    Uses a 'Judge LLM' to score responses for Groundedness and Relevance.
    """
    
    EVAL_PROMPT = """
    You are an expert AI Quality Auditor. Evaluate the provided (PROMPT, CONTEXT, RESPONSE) triplet.
    
    1. GROUNDEDNESS: Is the response purely based on the provided context? (0.0 to 1.0)
    2. RELEVANCE: Does the response effectively answer the user's prompt? (0.0 to 1.0)
    
    Return ONLY a JSON object: {"groundedness": 0.0, "relevance": 0.0, "reasoning": "brief note"}
    """

    @staticmethod
    async def evaluate(llm: Any, prompt: str, context: str, response: str) -> Dict[str, Any]:
        """Runs the automated quality evaluation via the Judge LLM."""
        try:
            input_text = f"PROMPT: {prompt}\nCONTEXT: {context}\nRESPONSE: {response}"
            
            # Simple Judge Call
            messages = [
                SystemMessage(content=JudgeEvaluator.EVAL_PROMPT),
                HumanMessage(content=input_text)
            ]
            
            # We use the same LLM for now, but in production, this would be a dedicated Judge (e.g. GPT-4o)
            result = await llm.ainvoke(messages)
            content = result.content if hasattr(result, "content") else str(result)
            
            # Extract JSON from potential markdown blocks
            if "```json" in content:
                content = content.split("```json")[-1].split("```")[0].strip()
            
            scores = json.loads(content)
            logger.info(f"⚖️ [JUDGE] LLMOps Scores: {scores}")
            return scores
        except Exception as e:
            logger.error(f"❌ [JUDGE] Evaluation failed: {e}")
            return {"groundedness": 0.5, "relevance": 0.5, "error": str(e)}
