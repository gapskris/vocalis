import abc
from typing import Optional, AsyncGenerator

class BaseTTSEngine(abc.ABC):
    """Abstract base class for all TTS engines (Piper, XTTS, etc.)"""
    
    @abc.abstractmethod
    async def synthesize(
        self, 
        text: str, 
        voice: Optional[str] = None, 
        language: str = "en",
        **kwargs
    ) -> str:
        """
        Synthesizes text and returns the path to the resulting WAV file.
        
        Args:
            text: The text to synthesize.
            voice: Optional voice model/speaker name.
            language: Language code (default 'en').
            **kwargs: Engine-specific parameters (length_scale, speed, etc.)
            
        Returns:
            str: Path to the generated WAV file.
        """
        pass

    @abc.abstractmethod
    async def is_ready(self) -> bool:
        """Checks if the engine is initialized and ready to process requests."""
        pass
