"""
Module 4: Voice Filter — Phonetic Post-Processor
=================================================
Transforms raw LLM output into clean, natural spoken-style text
before it reaches the TTS engine.

This is Layer 2 of the three-layer defence:
  Layer 1: Voice system prompt injection (prevents markdown at source)
  Layer 2: This filter (catches anything that escapes Layer 1)
  Layer 3: Sentence truncation guard (hard cap via voice_max_sentences)
"""

import re
from loguru import logger


# Common abbreviations that TTS reads as individual letters rather than words
ABBREVIATION_MAP = {
    r"\be\.g\.(?!\w)": "for example",
    r"\bi\.e\.(?!\w)": "that is",
    r"\betc\.\B": "and so on",
    r"\bvs\.\B": "versus",
    r"\bDr\.\B": "Doctor",
    r"\bMr\.\B": "Mister",
    r"\bMrs\.\B": "Missus",
    r"\bSt\.\B": "Saint",
    r"\bApr\.\B": "April",
    r"\bFeb\.\B": "February",
    r"\bJan\.\B": "January",
    r"\bDec\.\B": "December",
}


def _expand_abbreviations(text: str) -> str:
    """Replace TTS-unfriendly abbreviations with their spoken equivalents."""
    for pattern, replacement in ABBREVIATION_MAP.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    return text


def _strip_markdown(text: str) -> str:
    """Remove all markdown syntax that would produce robotic TTS output."""
    # Remove headers (# ## ###)
    text = re.sub(r"#{1,6}\s+", "", text)
    # Remove bold/italic (**text**, *text*, __text__, _text_)
    text = re.sub(r"\*{1,3}(.*?)\*{1,3}", r"\1", text)
    text = re.sub(r"_{1,2}(.*?)_{1,2}", r"\1", text)
    # Remove inline code (`code`)
    text = re.sub(r"`+[^`]*`+", "", text)
    # Remove code blocks (```...```)
    text = re.sub(r"```[\s\S]*?```", "", text)
    
    # [FIX] Swapped order: Remove markdown links [text](url) — keep text only
    # We do this BEFORE the general [brackets] cleanup so we don't lose the link text.
    text = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)
    
    # Remove citation brackets ([1], [Source: file.pdf], [NOTE])
    text = re.sub(r"\[.*?\]", "", text)
    
    # Remove horizontal rules (--- or ***)
    text = re.sub(r"^[-*_]{3,}\s*$", "", text, flags=re.MULTILINE)
    # Remove blockquotes (> text)
    text = re.sub(r"^\s*>\s+", "", text, flags=re.MULTILINE)
    return text


def _convert_lists_to_prose(text: str) -> str:
    """
    Convert markdown/numbered lists into natural spoken prose.
    e.g. '1. First item\n2. Second item' → 'First item. Second item.'
    """
    # Numbered lists: 1. item → item,
    text = re.sub(r"^\s*\d+\.\s+", "", text, flags=re.MULTILINE)
    # Bullet lists: - item or * item → item,
    text = re.sub(r"^\s*[-*]\s+", "", text, flags=re.MULTILINE)
    return text


def _normalize_whitespace(text: str) -> str:
    """Convert newlines into natural spoken pauses."""
    # Double newlines (paragraph breaks) -> sentence-ending period + space
    # [FIX] Only add a period if the preceding char isn't already punctuation
    text = re.sub(r"(?<![.!?])\n{2,}", ". ", text)
    text = re.sub(r"\n{2,}", " ", text)
    
    # Single newlines (list items) -> comma + space
    # [FIX] Only add a comma if the preceding char isn't already punctuation
    text = re.sub(r"(?<![.!?])\n", ", ", text)
    text = re.sub(r"\n", " ", text)
    
    # Clean up multiple spaces
    text = re.sub(r" {2,}", " ", text)
    
    # Clean up edge case punctuation sequences (e.g., ".,")
    text = re.sub(r"\.,", ".", text)
    text = re.sub(r",\.", ".", text)
    text = re.sub(r"\s+([,\.\?!])", r"\1", text)
    return text.strip()


def _split_into_sentences(text: str) -> list[str]:
    """Split text into individual sentences for the truncation guard."""
    # Split on sentence-ending punctuation followed by a space or end of string
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in sentences if s.strip()]


def apply_voice_filter(text: str, max_sentences: int = 99) -> str:
    """
    Final Sanitation Guard (Layer 3).
    Strips rogue markdown characters that may escape the DSPy optimizer.
    """
    if not text or not text.strip():
        return text

    # Layer 3a: Final markdown strip
    text = _strip_markdown(text)

    # Layer 3b: Normalize whitespace
    text = _normalize_whitespace(text)

    # Note: Sentence truncation (Layer 3c) is already handled by DSPy, 
    # but we keep the parameter for fallback safety.
    sentences = _split_into_sentences(text)
    if len(sentences) > max_sentences:
        text = " ".join(sentences[:max_sentences])
        if not text.endswith((".", "?", "!")):
            text += "."

    return text.strip()
