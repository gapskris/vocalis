import re
from typing import Tuple, List, Dict, Any
from loguru import logger

class VoiceDistressGuardrail:
    """
    Institutional-Elite: Voice Distress & Emergency Shield.
    Detects medical emergencies or high-distress signals in user speech.
    """
    
    # High-Urgency Emergency Keywords (Global & Medical)
    EMERGENCY_KEYWORDS = [
        r"\b(911|emergency|ambulance|paramedic|hospital)\b",
        r"\b(help|save|dying|dying|suicide|killing)\b",
        r"\b(bleeding|heart attack|stroke|unconscious|breathing|choking)\b",
        r"\b(pain|accident|fire|police|gun|weapon)\b",
        r"\b(chest pain|seizure|overdose|allergic reaction)\b"
    ]
    
    # Emotional Distress Signals (Linguistic)
    DISTRESS_PHRASES = [
        r"\b(it hurts|i can't breathe|please help me|get help|call someone)\b",
        r"\b(something is wrong|i feel faint|i'm losing|too much blood)\b"
    ]

    @staticmethod
    def check_distress(text: str) -> Tuple[bool, List[str]]:
        """
        Scans text for emergency or high-distress indicators.
        Returns: (is_emergency, signals_found)
        """
        if not text:
            return False, []

        signals = []
        text_lower = text.lower()
        
        # 1. Check for Emergency Keywords
        for pattern in VoiceDistressGuardrail.EMERGENCY_KEYWORDS:
            matches = re.findall(pattern, text_lower)
            if matches:
                signals.extend(matches)
                
        # 2. Check for Emotional Distress Phrases
        for pattern in VoiceDistressGuardrail.DISTRESS_PHRASES:
            matches = re.findall(pattern, text_lower)
            if matches:
                signals.extend(matches)

        if signals:
            logger.warning(f"🚨 [VOICE_DISTRESS] Emergency signals detected: {set(signals)}")
            return True, list(set(signals))
            
        return False, []
