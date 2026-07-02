import os
import asyncio
import platform
import tempfile
from typing import Optional
from core.engines.base import BaseTTSEngine
from utils.logger import logger

class PiperEngine(BaseTTSEngine):
    """Piper TTS Engine implementation using local binary execution."""
    
    def __init__(self, bin_dir: str, model_dir: str):
        self.bin_dir = bin_dir
        self.model_dir = model_dir
        self.piper_exe = os.path.join(
            bin_dir, 
            "piper", 
            "piper.exe" if platform.system() == "Windows" else "piper"
        )
        self.voice_models = {
            "en": "en_US-lessac-medium",
            "es": "es_ES-sharvard-medium",
            "fr": "fr_FR-siwis-medium",
            "de": "de_DE-thorsten-medium",
            "it": "it_IT-riccardo-medium",
            "pt": "pt_BR-edresson-low",
        }

    async def synthesize(
        self, 
        text: str, 
        voice: Optional[str] = None, 
        language: str = "en",
        **kwargs
    ) -> str:
        selected_voice = voice or self.voice_models.get(language, self.voice_models["en"])
        voice_path = os.path.join(self.model_dir, f"{selected_voice}.onnx")
        
        if not os.path.exists(voice_path):
            logger.warning(f"Piper voice model '{selected_voice}' not found. Falling back to English.")
            selected_voice = self.voice_models["en"]
            voice_path = os.path.join(self.model_dir, f"{selected_voice}.onnx")
            
        length_scale = kwargs.get("length_scale", 1.0)
        trace_id = kwargs.get("trace_id", "internal")
        
        tmp_path = os.path.join(
            tempfile.gettempdir(), 
            f"tts_piper_{trace_id}_{os.getpid()}_{tempfile.mktemp(dir='')}.wav"
        )

        try:
            process = await asyncio.create_subprocess_exec(
                self.piper_exe,
                "--model", voice_path,
                "--output_file", tmp_path,
                "--length_scale", str(length_scale),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            _, stderr = await process.communicate(input=text.encode("utf-8"))
            
            if process.returncode != 0:
                err_msg = stderr.decode()[:300]
                logger.error(f"Piper execution failed: {err_msg}")
                raise Exception(f"Piper failure: {err_msg}")
                
            return tmp_path
        except Exception as e:
            if os.path.exists(tmp_path): os.remove(tmp_path)
            raise e

    async def is_ready(self) -> bool:
        return os.path.exists(self.piper_exe)
