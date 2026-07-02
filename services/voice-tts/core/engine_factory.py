import os
from typing import Dict
from core.engines.base import BaseTTSEngine
from core.engines.piper_engine import PiperEngine
from core.engines.xtts_engine import XttsEngine

class EngineFactory:
    """Factory to manage and provide TTS engine instances."""
    
    _engines: Dict[str, BaseTTSEngine] = {}

    @classmethod
    def get_engine(cls, provider: str = "piper") -> BaseTTSEngine:
        """
        Returns a singleton instance of the requested engine.
        
        Args:
            provider: 'piper' or 'xtts'
        """
        if provider not in cls._engines:
            cls._initialize_engine(provider)
        
        return cls._engines[provider]

    @classmethod
    def _initialize_engine(cls, provider: str):
        # Configuration paths
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        bin_dir = os.path.join(base_dir, "bin")
        model_dir = os.path.join(base_dir, "models")

        if provider == "piper":
            cls._engines["piper"] = PiperEngine(bin_dir, model_dir)
        elif provider == "xtts":
            cls._engines["xtts"] = XttsEngine(model_dir)
        else:
            raise ValueError(f"Unsupported TTS provider: {provider}")

    @classmethod
    def register_engine(cls, name: str, engine: BaseTTSEngine):
        """Allows manual registration of custom engines."""
        cls._engines[name] = engine
