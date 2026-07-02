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
    # Remove markdown links [text](url) - keep text only
    text = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)
    # Remove citation brackets ([1], [Source: file.pdf])
    text = re.sub(r"\[.*?\]", "", text)
    # Remove horizontal rules
    text = re.sub(r"^[-*_]{3,}\s*$", "", text, flags=re.MULTILINE)
    # Remove blockquotes
    text = re.sub(r"^\s*>\s+", "", text, flags=re.MULTILINE)
    return text

def _normalize_whitespace(text: str) -> str:
    """Convert newlines and extra spaces into natural spoken pauses."""
    text = re.sub(r"(?<![.!?])\n{2,}", ". ", text) # paragraph breaks -> periods
    text = re.sub(r"\n{2,}", " ", text)
    text = re.sub(r"(?<![.!?])\n", ", ", text) # single newlines -> commas
    text = re.sub(r"\n", " ", text)
    text = re.sub(r" {2,}", " ", text)
    return text.strip()

def apply_voice_filter(text: str, max_sentences: int = 99) -> str:
    """
    Transforms raw LLM output into clean, natural spoken-style text.
    Essential for institutional-grade acoustic bridges.
    """
    if not text or not text.strip():
        return text

    text = _expand_abbreviations(text)
    text = _strip_markdown(text)
    text = _normalize_whitespace(text)

    # Simple sentence splitting for truncation
    sentences = re.split(r"(?<=[.!?])\s+", text)
    if len(sentences) > max_sentences:
        text = " ".join(sentences[:max_sentences])
        if not text.endswith((".", "?", "!")):
            text += "."

    return text.strip()
