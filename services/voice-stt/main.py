import os
import shutil
import tempfile
import asyncio
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends, Request
from faster_whisper import WhisperModel
import torch
import ctypes
from utils.logger import logger, setup_logging

# --- Windows GPU / DLL Path Fix ---
if os.name == "nt":
    # Explicitly add pip-installed nvidia libraries to DLL search path
    try:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        env_paths = [
            os.path.join(base_dir, ".vocalis_agentic", "Lib", "site-packages"),
            os.path.join(base_dir, ".vocalis_env", "Lib", "site-packages"),
            os.path.join(base_dir, "venv", "Lib", "site-packages")
        ]
        for site_packages in env_paths:
            if os.path.exists(site_packages):
                # 1. Nvidia libs
                for lib in ["cublas", "cudnn"]:
                    bin_path = os.path.join(site_packages, "nvidia", lib, "bin")
                    if os.path.exists(bin_path):
                        os.add_dll_directory(bin_path)
                        os.environ["PATH"] = bin_path + os.pathsep + os.environ["PATH"]
                
                # 2. Torch libs
                torch_lib = os.path.join(site_packages, "torch", "lib")
                if os.path.exists(torch_lib):
                    os.add_dll_directory(torch_lib)
                    os.environ["PATH"] = torch_lib + os.pathsep + os.environ["PATH"]
                    logger.info(f"Added Torch DLL path: {torch_lib}")
                
                # 3. Torchaudio libs
                ta_lib = os.path.join(site_packages, "torchaudio", "lib")
                if os.path.exists(ta_lib):
                    os.add_dll_directory(ta_lib)
                    os.environ["PATH"] = ta_lib + os.pathsep + os.environ["PATH"]
                    logger.info(f"Added Torchaudio DLL path: {ta_lib}")
    except Exception as e:
        logger.warning(f"Windows DLL fix failed: {e}")

from core.security import get_api_key
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration

# Load environment using standardized logic
def init_env():
    env_path = os.path.join(os.path.dirname(__file__), "../../.env")
    if os.path.exists(env_path):
        load_dotenv(dotenv_path=env_path)
    else:
        load_dotenv() # Fallback to local .env

init_env()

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
app = FastAPI(title="Vocalis Voice STT Service")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Concurrency Control: Semaphore to prevent GPU/CPU thrashing
MAX_CONCURRENT_STT = int(os.getenv("MAX_CONCURRENT_STT", 2))
stt_semaphore = asyncio.Semaphore(MAX_CONCURRENT_STT)

# Configure logging
setup_logging("voice-stt")

# STT Engine Configuration
# Engine Options: 
# - groq: Only Groq Cloud HW API
# - gpu: Only local GPU (Faster-Whisper)
# - hybrid: Groq first, then local GPU fallback
STT_ENGINE = os.getenv("STT_ENGINE", "groq").lower()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_WHISPER_MODEL = os.getenv("GROQ_WHISPER_MODEL", "whisper-large-v3")

MODEL_SIZE = os.getenv("WHISPER_MODEL", "large-v3-turbo")
DEVICE = os.getenv("WHISPER_DEVICE", "cuda") # or "cpu"
COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "float16") # or "int8" for CPU

# 1. Initialize Groq HW Engine
groq_client = None
if STT_ENGINE in ["groq", "hybrid"]:
    if GROQ_API_KEY:
        logger.info(f"Initializing Groq STT Engine (Model: {GROQ_WHISPER_MODEL})...")
        from groq import Groq
        groq_client = Groq(api_key=GROQ_API_KEY)
    else:
        logger.warning("STT_ENGINE involves Groq but GROQ_API_KEY is missing. Falling back to Local GPU.")
        if STT_ENGINE == "groq":
             logger.error("STT_ENGINE is 'groq' but no API Key found. Service will degrade.")

# 2. Initialize Local GPU Engine
model = None
if STT_ENGINE in ["gpu", "hybrid"] or (STT_ENGINE == "groq" and not GROQ_API_KEY):
    logger.info(f"Loading Local Whisper model: {MODEL_SIZE} on {DEVICE} ({COMPUTE_TYPE})...")
    try:
        model = WhisperModel(MODEL_SIZE, device=DEVICE, compute_type=COMPUTE_TYPE)
    except Exception as e:
        logger.error(f"Failed to load Whisper on {DEVICE}: {e}. Trying float32 on CPU...")
        model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="float32")

# Load Silero VAD model for real-time detection
logger.info("Loading Silero VAD model...")
vad_model, vad_utils = torch.hub.load(repo_or_dir='snakers4/silero-vad',
                                    model='silero_vad',
                                    force_reload=False,
                                    onnx=False)
(get_speech_timestamps, save_audio, read_audio, VADIterator, collect_chunks) = vad_utils

@app.get("/health")
async def health():
    return {"status": "ok", "model": MODEL_SIZE, "device": DEVICE, "vad": "active"}

@app.post("/vad")
@limiter.limit("60/minute")
async def vad(
    request: Request,
    file: UploadFile = File(...),
    threshold: float = Form(0.5),
    _api_key: str = Depends(get_api_key)
):
    """
    Sub-second Voice Activity Detection.
    Accepts raw audio chunk and returns binary speech detection status.
    """
    try:
        import numpy as np
        import io
        import soundfile as sf
        
        # Read small chunk
        content = await file.read()
        audio_data, sample_rate = sf.read(io.BytesIO(content))
        
        # Ensure it's 16kHz for Silero
        if sample_rate != 16000:
            import resampy
            audio_data = resampy.resample(audio_data, sample_rate, 16000)
            sample_rate = 16000
            
        # Convert to torch tensor
        audio_tensor = torch.from_numpy(audio_data.astype(np.float32))
        
        # Detect speech
        speech_probs = vad_model(audio_tensor, sample_rate).item()
        
        return {
            "is_speech": speech_probs >= threshold,
            "probability": speech_probs
        }
    except Exception as e:
        logger.error(f"VAD check failed: {e}")
        return {"is_speech": False, "error": str(e)}

async def _transcribe_groq(file_path: str, language: str = None, prompt: str = None):
    """Transcription using Groq Cloud HW."""
    if not groq_client:
        raise ValueError("Groq client not initialized")
    
    # Run in thread to avoid blocking event loop
    with open(file_path, "rb") as audio_file:
        transcription = await asyncio.to_thread(
            groq_client.audio.transcriptions.create,
            file=(os.path.basename(file_path), audio_file.read()),
            model=GROQ_WHISPER_MODEL,
            prompt=prompt,
            response_format="verbose_json",
            language=language
        )
    return {
        "text": transcription.text,
        "language": transcription.language,
        "duration": transcription.duration,
        "engine": "groq"
    }

async def _transcribe_local(file_path: str, language: str, task: str, prompt: str, 
                             vad_threshold: float, min_speech_ms: int, min_silence_ms: int):
    """Transcription using Local GPU (faster-whisper)."""
    if not model:
        raise ValueError("Local Whisper model not initialized")

    async with stt_semaphore:
        segments, info = await asyncio.to_thread(
            model.transcribe,
            file_path,
            beam_size=5,
            language=language,
            task=task,
            initial_prompt=prompt,
            vad_filter=True,
            vad_parameters={
                "threshold": vad_threshold,
                "min_speech_duration_ms": min_speech_ms,
                "min_silence_duration_ms": min_silence_ms
            },
            compression_ratio_threshold=2.0,
            temperature=0.0,
            no_speech_threshold=0.6,
            condition_on_previous_text=False,
            log_prob_threshold=-1.0,
        )
        
        # Simple segment join for internal processing
        text_parts = [s.text.strip() for s in segments if s.text.strip()]
        return {
            "text": " ".join(text_parts).strip(),
            "language": info.language,
            "duration": info.duration,
            "engine": "gpu",
            "language_probability": info.language_probability
        }

@app.post("/transcribe")
@limiter.limit("20/minute")
async def transcribe(
    request: Request,
    file: UploadFile = File(...),
    language: str = Form(None),
    task: str = Form("transcribe"), # "transcribe" or "translate"
    initial_prompt: str = Form(None), # Optional context hints
    vad_threshold: float = Form(0.5), # VAD threshold (0-1)
    min_speech_duration_ms: int = Form(250),
    min_silence_duration_ms: int = Form(100),
    _api_key: str = Depends(get_api_key) # Phase 47: Security Hardening
):
    """
    Transcribes/Translates an uploaded audio file using Tri-Mode Hardware (Groq/GPU/Hybrid).
    """
    tmp_path = None
    trace_id = request.headers.get("X-Trace-ID", "internal")
    
    try:
        # Normalize language
        language = language if language and language.strip() else None
        
        ext = os.path.splitext(file.filename or "audio.webm")[1] or ".webm"
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=ext, prefix=f"stt_{trace_id}_")
        os.close(tmp_fd)
        
        with open(tmp_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        with logger.contextualize(trace_id=trace_id):
            logger.info(f"Processing audio: {file.filename} (Engine={STT_ENGINE}, Task={task})")

            stt_result = None
            last_error = None

            # 1. Attempt Groq HW (Cloud Acceleration)
            if STT_ENGINE in ["groq", "hybrid"] and groq_client:
                try:
                    logger.info(f"[{trace_id}] ⚡ Engine: GROQ HW | Lang: {language or 'auto'}")
                    stt_result = await _transcribe_groq(tmp_path, language, initial_prompt)
                except Exception as e:
                    last_error = str(e)
                    logger.warning(f"[{trace_id}] ❌ GROQ HW Failed: {e}")
                    if STT_ENGINE == "groq":
                        raise HTTPException(status_code=502, detail=f"Groq HW failed: {last_error}")

            # 2. Fallback to Local GPU (Whisper/CUDA)
            if not stt_result and STT_ENGINE in ["gpu", "hybrid"] and model:
                try:
                    logger.info(f"[{trace_id}] 🖥️  Engine: LOCAL GPU | Lang: {language or 'auto'}")
                    stt_result = await _transcribe_local(
                        tmp_path, language, task, initial_prompt,
                        vad_threshold, min_speech_duration_ms, min_silence_duration_ms
                    )
                except Exception as e:
                    logger.error(f"[{trace_id}] ❌ LOCAL GPU Failed: {e}")
                    raise HTTPException(status_code=500, detail=f"All STT engines failed. Last error: {last_error or str(e)}")

            if not stt_result:
                 raise HTTPException(status_code=500, detail="No STT engine available for requested mode.")

            # --- INSTITUTIONAL POST-PROCESSING ---
            full_text = stt_result["text"]
            
            # 1. Word Loop Detection (Prevent AI "stuttering" artifacts)
            words = [w for w in full_text.strip().split() if w]
            if len(words) >= 4:
                loop_found = False
                for i in range(len(words) - 4):
                    if words[i:i+2] == words[i+2:i+4]:
                        words = words[:i+2]
                        loop_found = True; break
                if not loop_found and len(words) >= 6:
                    for i in range(len(words) - 6):
                        if words[i:i+3] == words[i+3:i+6]:
                            words = words[:i+3]; break
            
            full_text = " ".join(words).strip()

            # 2. Hallucination Filtering (Acoustic Noise suppression)
            HALLUCINATION_PHRASES = {"thank you.", "thanks for watching.", "thank you for watching.", "♪", "[music]"}
            
            # Confidence gating for local model detection
            if stt_result["engine"] == "gpu":
                prob = stt_result.get("language_probability", 1.0)
                if language is None and stt_result["language"] != "en" and prob < 0.3:
                    full_text = ""
            
            if full_text.lower().strip(".") in HALLUCINATION_PHRASES:
                full_text = ""

            logger.info(f"[{trace_id}] ✅ SUCCESS | Engine: {stt_result['engine']} | Text: '{full_text[:60]}'")

            return {
                "text": full_text,
                "language": stt_result["language"],
                "duration": stt_result["duration"],
                "engine": stt_result["engine"],
                "trace_id": trace_id
            }

    except Exception as e:
        logger.error(f"Transcription failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception as e:
                logger.error(f"Failed to cleanup {tmp_path}: {e}")

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8007))
    uvicorn.run(app, host="0.0.0.0", port=port)
