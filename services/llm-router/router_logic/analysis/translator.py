from loguru import logger
from typing import Tuple, Optional

async def detect_and_translate_to_english(text: str, provider: Optional[str] = None, model_name: Optional[str] = None, api_key: Optional[str] = None) -> Tuple[str, str]:
    """
    Detects the language of the input text and translates it to English.
    Returns: (translated_text, original_language_name)
    """
    if not text or len(text.strip()) < 2:
        return text, "English"

    # Optimization: If it looks like English, skip detection to save latency
    # (Checking for common English words or just letting the LLM handle it)
    
    try:
        system_prompt = (
            "You are a translation expert. Your task is two-fold:\n"
            "1. Detect the language of the input text.\n"
            "2. Translate the input text into clear, concise English.\n"
            "Output format: [LANGUAGE_NAME] | [TRANSLATED_TEXT]\n"
            "Example input: 'Hola, ¿cómo estás?'\n"
            "Example output: Spanish | Hello, how are you?\n"
            "If the text is already in English, output: English | [ORIGINAL_TEXT]"
        )
        
        # Phase 68: Use resilient fallback invocation
        from router_logic.router import invoke_with_fallback
        from langchain_core.messages import HumanMessage, SystemMessage
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=text)
        ]
        
        response, _ = await invoke_with_fallback(
            messages,
            provider_name=provider,
            max_tokens=200,
            temperature=0
        )
        content = response.content.strip()
        
        if "|" in content:
            parts = content.split("|", 1)
            lang = parts[0].strip()
            translated = parts[1].strip()
            logger.info(f"[Translator] Detected: {lang}, Translated: {translated[:50]}...")
            return translated, lang
        
        return text, "English"
        
    except Exception as e:
        logger.error(f"Detection/Translation to English failed: {e}")
        return text, "English"

async def translate_from_english(text: str, target_language: str, provider: Optional[str] = None, model_name: Optional[str] = None, api_key: Optional[str] = None) -> str:
    """
    Translates English text back to the target language.
    """
    if not text or target_language.lower() == "english":
        return text

    try:
        system_prompt = (
            f"You are a translation expert. Translate the following English text into {target_language}.\n"
            "Rules:\n"
            "1. Preserve the meaning and tone.\n"
            "2. Output ONLY the translated text.\n"
            "3. Do not include any explanations."
        )
        
        # Phase 68: Use resilient fallback invocation
        from router_logic.router import invoke_with_fallback
        from langchain_core.messages import HumanMessage, SystemMessage
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=text)
        ]
        
        response, _ = await invoke_with_fallback(
            messages,
            provider_name=provider,
            max_tokens=500,
            temperature=0
        )
        translated = response.content.strip()
        logger.info(f"[Translator] Translated back to {target_language}: {translated[:50]}...")
        return translated
        
    except Exception as e:
        logger.error(f"Translation from English failed: {e}")
        return text
