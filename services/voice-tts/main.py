import os
import asyncio
import tempfile
import platform
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from utils.logger import logger, setup_logging
from core.security import get_api_key
from dotenv import load_dotenv
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from core.engine_factory import EngineFactory

# Standardized Environment Loading
env_path = os.path.join(os.path.dirname(__file__), "../../.env")
if os.path.exists(env_path):
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()

# Sentry initialization
SENTRY_DSN = os.getenv("SENTRY_DSN")
if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[FastApiIntegration()],
        traces_sample_rate=1.0,
        environment=os.getenv("ENVIRONMENT", "development")
    )

# Rate Limiter setup
limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])
app = FastAPI(title="Vocalis Voice TTS Service")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Concurrency Control: Semaphore to prevent CPU thrashing
MAX_CONCURRENT_TTS = int(os.getenv("MAX_CONCURRENT_TTS", 4))
tts_semaphore = asyncio.Semaphore(MAX_CONCURRENT_TTS)

# Configure logging
setup_logging("voice-tts")

class TTSRequest(BaseModel):
    text: str
    voice: Optional[str] = None # Optional override (e.g. model name for Piper or speaker name for XTTS)
    language: str = "en" # Default to English
    length_scale: float = 1.0
    provider: str = "piper" # 'piper' or 'xtts'
    speaker_wav: Optional[str] = None # For XTTS cloning (base64 or path)

@app.get("/health")
async def health():
    # Use Factory to check engines if needed, but for now just generic status
    return {
        "status": "ok", 
        "engines": ["piper", "xtts"]
    }

@app.post("/synthesize")
@limiter.limit("30/minute")
async def synthesize(request: Request, tts_request: TTSRequest, background_tasks: BackgroundTasks, _api_key: str = Depends(get_api_key)):
    """Synthesizes text into speech using the requested provider and returns a WAV audio stream."""
    if not tts_request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    trace_id = request.headers.get("X-Trace-ID", "internal")

    try:
        # Get engine from factory
        engine = EngineFactory.get_engine(tts_request.provider)
        
        with logger.contextualize(trace_id=trace_id):
            logger.info(f"Synthesizing using {tts_request.provider}: {tts_request.text[:50]}...")

            # Phase 5: Deep Concurrency Hardening
            async with tts_semaphore:
                tmp_path = await engine.synthesize(
                    text=tts_request.text,
                    voice=tts_request.voice,
                    language=tts_request.language,
                    length_scale=tts_request.length_scale,
                    trace_id=trace_id,
                    speaker_wav=tts_request.speaker_wav
                )
        
        if not tmp_path or not os.path.exists(tmp_path):
             raise HTTPException(status_code=500, detail="Synthesis failed to produce an output file.")

        def remove_file(path: str):
            try:
                if path and os.path.exists(path):
                    os.remove(path)
            except Exception as e:
                logger.error(f"Cleanup failed for {path}: {e}")

        background_tasks.add_task(remove_file, tmp_path)

        def iterfile():
            with open(tmp_path, mode="rb") as f:
                yield from f

        return StreamingResponse(
            iterfile(), 
            media_type="audio/wav", 
            headers={"X-Trace-ID": trace_id, "X-TTS-Engine": tts_request.provider}
        )

    except Exception as e:
        logger.error(f"Synthesis error: {str(e)}")
        if isinstance(e, HTTPException): raise e
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8008))
    uvicorn.run(app, host="0.0.0.0", port=port)
