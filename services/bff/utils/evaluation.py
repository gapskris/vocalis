from sqlalchemy.orm import Session
from core.clients.llm_router import llm_router_client, EvaluationRequest
from models import Message
from utils.logger import logger
import asyncio

async def evaluate_message_groundedness(
    db: Session,
    message_id: int,
    query: str,
    answer: str,
    context: str,
    provider: str = "groq",
    model_name: str = "llama-3.3-70b-versatile"
):
    """
    Background Task: Evaluates the groundedness of an AI response.
    Satisfies HTI-1 'Active Transparency' requirement.
    """
    try:
        if not context or not answer:
            logger.warning(f"[Eval] Skipping evaluation for Message {message_id}: Missing context/answer")
            return

        req = EvaluationRequest(
            query=query,
            answer=answer,
            context=context,
            provider=provider,
            model_name=model_name
        )

        logger.info(f"[Eval] Triggering 'Judge LLM' for Message {message_id}")
        result = await llm_router_client.analyze_evaluation(req)
        
        # Expecting result like {"groundedness": 0.95, "relevance": 0.9, "reasoning": "..."}
        groundedness = result.get("groundedness", 1.0)
        relevance = result.get("relevance", 1.0)
        
        # Update the message record
        db.query(Message).filter(Message.id == message_id).update({
            "groundedness_score": groundedness,
            "relevance_score": relevance
        })
        db.commit()
        
        logger.info(f"[Eval] Message {message_id} Harden Score: {groundedness}")

    except Exception as e:
        logger.error(f"[Eval] Failed to evaluate message {message_id}: {str(e)}")
        db.rollback()

def start_background_evaluation(db: Session, **kwargs):
    """Triggers the evaluation without blocking the chat response."""
    asyncio.create_task(evaluate_message_groundedness(db, **kwargs))
