import dspy
import os
from typing import Optional
from loguru import logger
from router_logic.config import settings

"""
Module 4 Upgrade: DSPy Spoken-Style Optimizer
=============================================
This module uses DSPy to programmatically transform raw LLM/RAG output
into human-natural spoken language. It is a 'Secondary Pass' architecture.
"""

class SpokenStyleSignature(dspy.Signature):
    """
    Transform raw information (potentially containing markdown, tables, or citations) 
    into a natural, concise spoken-style response suitable for a voice assistant.
    """
    input_text = dspy.InputField(desc="Raw text from RAG or LLM containing facts, markdown, or tables.")
    max_sentences = dspy.InputField(desc="Hard limit on the number of sentences for the response.")
    spoken_text = dspy.OutputField(desc="A natural, warm, and concise spoken version of the input. No markdown.")

class VoiceProcessor(dspy.Module):
    def __init__(self):
        super().__init__()
        # Use ChainOfThought to help the model internalize the transition from 
        # visual-markdown to auditory-prose.
        self.processor = dspy.ChainOfThought(SpokenStyleSignature)

    def forward(self, input_text: str, max_sentences: int = 3):
        return self.processor(input_text=input_text, max_sentences=max_sentences)

# Global optimizer instance
_optimizer = None

def get_voice_optimizer():
    """Lazy initialization of the DSPy optimizer."""
    global _optimizer
    if _optimizer is None:
        try:
            # Configure DSPy to use Groq for ultra-fast secondary pass inference
            # Groq is OpenAI-compatible, so we use the openai/ prefix with litellm
            lm = dspy.LM(
                model=f"openai/{settings.GROQ_MODEL}",
                api_key=settings.GROQ_API_KEY,
                api_base="https://api.groq.com/openai/v1",
                max_tokens=300,
                temperature=0.3
            )
            dspy.configure(lm=lm)
            _optimizer = VoiceProcessor()
            logger.info(f"DSPy Voice Optimizer initialized using Groq ({settings.GROQ_MODEL})")
        except Exception as e:
            logger.error(f"Failed to initialize DSPy Optimizer: {e}")
            # Fallback will be handled in main.py
            return None
    return _optimizer

async def optimize_for_voice(text: str, max_sentences: int = 3) -> str:
    """
    Primary entry point: Takes raw text and returns optimized spoken text via DSPy.
    """
    optimizer = get_voice_optimizer()
    if not optimizer:
        return text # Fallback to raw if optimizer fails
    
    try:
        # DSPy is synchronous in its current stable release, but litellm inside is fast
        # Note: If high concurrency is expected, we would wrap this in a threadpool
        prediction = optimizer.forward(input_text=text, max_sentences=max_sentences)
        
        # Strip any accidental leading/trailing quotes sometimes added by LLMs
        result = prediction.spoken_text.strip().strip('"').strip("'")
        
        logger.debug(f"DSPy Optimization Completed. Input length: {len(text)} -> Output sentences: {max_sentences}")
        return result
    except Exception as e:
        logger.warning(f"DSPy Optimization failed: {e}. Falling back to raw text.")
        return text
