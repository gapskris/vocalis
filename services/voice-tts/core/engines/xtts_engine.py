import os
import tempfile
import torch
from typing import Optional
from core.engines.base import BaseTTSEngine
from utils.logger import logger

class XttsEngine(BaseTTSEngine):
    """
    Coqui XTTS v2 Engine implementation.
    Supports high-fidelity synthesis and zero-shot voice cloning.
    """
    
    def __init__(self, model_dir: str):
        self.model_dir = model_dir
        self.model = None
        # Detect device: CUDA is highly recommended for XTTS v2
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"XTTS v2 using device: {self.device}")
        
    async def initialize(self):
        """Lazy initialization of the heavy XTTS model weights."""
        if self.model is not None:
            return
            
        try:
            from TTS.api import TTS
            logger.info("Loading XTTS v2 model... This may take a moment.")
            
            # Note: The 'TTS' library will download weights to the cache directory 
            # if not found. We use the multilingual v2 model.
            self.model = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(self.device)
            
            logger.info("XTTS v2 Model successfully initialized.")
        except Exception as e:
            logger.error(f"Failed to initialize XTTS v2: {e}")
            raise e

    async def synthesize(
        self, 
        text: str, 
        voice: Optional[str] = None, 
        language: str = "en",
        **kwargs
    ) -> str:
        """
        Synthesize text to speech using XTTS v2.
        
        Args:
            text: The text to synthesize.
            voice: (Optional) Not used directly for XTTS; 'speaker_wav' is used instead.
            language: ISO language code (default 'en').
            **kwargs: Includes 'speaker_wav' (path to cloning reference) and 'trace_id'.
        """
        await self.initialize()
        
        trace_id = kwargs.get("trace_id", "internal")
        speaker_wav = kwargs.get("speaker_wav") # Reference audio for cloning
        
        if not speaker_wav or not os.path.exists(speaker_wav):
            logger.warning(f"XTTS: speaker_wav not found at {speaker_wav}. Falling back to default if possible.")
            # If no speaker_wav is provided, XTTS requires a reference. 
            # We should ideally have a default reference in the models dir.
            default_ref = os.path.join(self.model_dir, "default_speaker.wav")
            if os.path.exists(default_ref):
                speaker_wav = default_ref
            else:
                raise ValueError("XTTS requires a valid 'speaker_wav' reference for cloning.")

        tmp_path = os.path.join(
            tempfile.gettempdir(), 
            f"tts_xtts_{trace_id}_{os.getpid()}_{tempfile.mktemp(dir='')}.wav"
        )
        
        try:
            # Perform synthesis
            # XTTS v2 is a heavy operation; using to_file for simplicity in this bridge
            self.model.tts_to_file(
                text=text,
                speaker_wav=speaker_wav,
                language=language,
                file_path=tmp_path
            )
            
            logger.info(f"XTTS Synthesized {len(text)} chars to {tmp_path}")
            return tmp_path
            
        except Exception as e:
            logger.error(f"XTTS Synthesis failed: {e}")
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            raise e

    async def is_ready(self) -> bool:
        return self.model is not None
