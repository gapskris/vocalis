"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { useToast } from "./useToast";
import { usePulse } from "@/app/context/PulseContext";
import { fetchWithAuth, fetchWithAuthFormData } from "@/lib/api";

interface UseVoiceProps {
  botId: number;
  conversationId?: number | null;          // ← NEW: keep voice in same conversation
  botConfig?: {
    name?: string;
    first_message?: string;
    model_name?: string;
    voice_barge_in_enabled?: boolean;
  } | null;
  messages: Array<{ role: string; text: string }>;
  loading: boolean;
  onTranscript: (text: string) => void;
  onSpeechProcessed?: (result: any) => void;
}

// ─── VAD Tuning Constants ─────────────────────────────────────────────────────
const VAD_POLL_MS             = 100;  // amplitude polling interval (ms)
const VAD_AMPLITUDE_THRESHOLD = 20;   // RELAXED: 25 -> 20; catch softer voices.
const VAD_SPEECH_ONSET_TICKS  = 2;    // RELAXED: 5 -> 2; catch the first syllable (200ms).
const VAD_SILENCE_TICKS       = 35;   // RELAXED: 25 -> 35; allow 3.5s pause mid-sentence.
const VAD_MIN_RECORDING_MS    = 500;  // RELAXED: 1500 -> 500; allow short "Yes"/"No"/"Bot".

export function useVoice({ botId, conversationId, botConfig, messages, loading, onTranscript, onSpeechProcessed }: UseVoiceProps) {
  // ── States ──────────────────────────────────────────────────────────────────
  const [isListening,  setIsListening]  = useState(false);
  const [isSpeaking,   setIsSpeaking]   = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [callState, _setCallState] = useState<'idle' | 'ringing' | 'connected' | 'error'>('idle');
  const callStateRef = useRef<'idle' | 'ringing' | 'connected' | 'error'>('idle');
  const setCallState = (s: typeof callState) => { callStateRef.current = s; _setCallState(s); };

  const [voiceEnabled,          setVoiceEnabled]          = useState(false);
  const [isRecognitionAvailable, setIsRecognitionAvailable] = useState(false);
  const [isMediaRecorderAvailable, setIsMediaRecorderAvailable] = useState(false);

  const toast = useToast();
  const { updateTranscript, recordInterruption, setListeningStatus } = usePulse();

  // ── Refs ─────────────────────────────────────────────────────────────────────
  const micStreamRef        = useRef<MediaStream | null>(null);      // kept alive for the whole call
  const mediaRecorderRef    = useRef<MediaRecorder | null>(null);    // per-utterance recorder
  const audioChunksRef      = useRef<Blob[]>([]);
  const audioPlayerRef      = useRef<HTMLAudioElement | null>(null);
  const recognitionRef      = useRef<any>(null);
  const audioContextRef     = useRef<AudioContext | null>(null);
  const analyserRef         = useRef<AnalyserNode | null>(null);
  const micSourceRef        = useRef<MediaStreamAudioSourceNode | null>(null); // FIX: track source to avoid stacking
  const vadIntervalRef      = useRef<ReturnType<typeof setInterval> | null>(null);
  const ringOscillatorRef   = useRef<OscillatorNode | null>(null);
  const voiceAbortRef       = useRef<AbortController | null>(null);
  const webSocketRef        = useRef<WebSocket | null>(null);
  const traceIdRef          = useRef<string>(`ws_${Math.random().toString(36).substring(7)}`);

  // VAD state machine refs (no re-renders)
  const isRecordingUtteranceRef = useRef(false);
  const utteranceStartTimeRef   = useRef(0);
  const silenceTicksRef         = useRef(0);
  const speechTicksRef          = useRef(0);
  const isAIRespondingRef       = useRef(false); // gate: don't start new utterance while AI speaks
  const isUtteranceValidRef     = useRef(false); // only send if speech duration was met

  // Track latest conversationId without stale closures
  const conversationIdRef = useRef<number | null | undefined>(conversationId);
  useEffect(() => { conversationIdRef.current = conversationId; }, [conversationId]);

  // ── Browser capability detection ─────────────────────────────────────────────
  useEffect(() => {
    if (typeof window !== "undefined") {
      // MediaRecorder availability — not supported in very old browsers or iOS < 14.3
      setIsMediaRecorderAvailable(
        typeof MediaRecorder !== 'undefined' &&
        typeof navigator?.mediaDevices?.getUserMedia === 'function'
      );

      const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
      if (SpeechRecognition) {
        setIsRecognitionAvailable(true);
        const recognition = new SpeechRecognition();
        recognition.continuous    = true;
        recognition.interimResults = true;
        recognition.lang          = 'en-US';
        recognition.onresult = (event: any) => {
          let transcript = "";
          for (let i = event.resultIndex; i < event.results.length; ++i) {
            if (event.results[i].isFinal) transcript += event.results[i][0].transcript;
          }
          if (transcript) onTranscript(transcript);
        };
        recognition.onend = () => setIsListening(false);
        recognitionRef.current = recognition;
      }
      audioPlayerRef.current = new Audio();
      audioPlayerRef.current.onplay  = () => setIsSpeaking(true);
      audioPlayerRef.current.onended = () => {
        setIsSpeaking(false);
        // isAIRespondingRef.current = false; // logic moved to WebSocket messages
        // Auto-resume VAD loop after AI finishes speaking
        if (callStateRef.current === 'connected' && micStreamRef.current) {
          console.log("[VAD] Resuming listening after AI response");
          // setIsListening(true);
          // startVADLoop(micStreamRef.current);
        }
      };
    }
  }, [onTranscript]); // eslint-disable-line react-hooks/exhaustive-deps

  // ── AudioContext helpers ──────────────────────────────────────────────────────
  const initAudioContext = () => {
    if (typeof window === "undefined") return;
    if (!audioContextRef.current) {
      audioContextRef.current = new (window.AudioContext || (window as any).webkitAudioContext)();
    }
    if (audioContextRef.current.state === 'suspended') {
      audioContextRef.current.resume();
    }
  };

  const closeAudioContext = () => {
    audioContextRef.current?.close().catch(() => {});
    audioContextRef.current = null;
    analyserRef.current = null;
  };

  // ── Ringtone ─────────────────────────────────────────────────────────────────
  const stopRingTone = () => {
    try { ringOscillatorRef.current?.stop(); ringOscillatorRef.current?.disconnect(); } catch {}
    ringOscillatorRef.current = null;
  };

  const playRingTone = () => {
    try {
      stopRingTone();
      initAudioContext();
      if (!audioContextRef.current) return;
      const ctx   = audioContextRef.current;
      const osc1  = ctx.createOscillator();
      const osc2  = ctx.createOscillator();
      const gain  = ctx.createGain();
      osc1.type = 'sine'; osc1.frequency.value = 440;
      osc2.type = 'sine'; osc2.frequency.value = 480;
      gain.gain.value = 0;
      osc1.connect(gain); osc2.connect(gain); gain.connect(ctx.destination);
      osc1.start(); osc2.start();
      ringOscillatorRef.current = osc1;
      const pulse = (t: number) => {
        if (callStateRef.current !== 'ringing' || !audioContextRef.current) return;
        gain.gain.setTargetAtTime(0.3, t, 0.05);
        gain.gain.setTargetAtTime(0, t + 2.0, 0.05);
      };
      pulse(ctx.currentTime);
      const iv = setInterval(() => {
        callStateRef.current === 'ringing' && audioContextRef.current
          ? pulse(audioContextRef.current.currentTime)
          : clearInterval(iv);
      }, 4000);
    } catch (err) { console.error("[Voice] Ringtone failed:", err); }
  };

  // ── VAD Loop ─────────────────────────────────────────────────────────────────
  const stopVADLoop = () => {
    if (vadIntervalRef.current) {
      clearInterval(vadIntervalRef.current);
      vadIntervalRef.current = null;
    }
  };

  const startVADLoop = (stream: MediaStream) => {
    stopVADLoop();
    initAudioContext();
    if (!audioContextRef.current) return;

    // FIX: disconnect previous source before creating a new one
    // Without this, each call after an utterance stacks another source onto
    // the same AnalyserNode, compounding distortion with every exchange.
    if (micSourceRef.current) {
      try { micSourceRef.current.disconnect(); } catch {}
      micSourceRef.current = null;
    }

    const source  = audioContextRef.current.createMediaStreamSource(stream);
    const analyser = audioContextRef.current.createAnalyser();
    analyser.fftSize = 256;
    source.connect(analyser);
    micSourceRef.current = source;
    analyserRef.current  = analyser;

    const dataArray = new Uint8Array(analyser.frequencyBinCount);

    silenceTicksRef.current = 0;
    speechTicksRef.current  = 0;

    vadIntervalRef.current = setInterval(() => {
      // Stop polling if call ended or AI is responding
      if (callStateRef.current !== 'connected' || isAIRespondingRef.current) {
        if (isRecordingUtteranceRef.current) stopUtteranceAndSend();
        stopVADLoop();
        return;
      }

      analyser.getByteFrequencyData(dataArray);
      const avg = dataArray.reduce((a, b) => a + b, 0) / dataArray.length;
      const isSpeech = avg > VAD_AMPLITUDE_THRESHOLD;

      if (!isRecordingUtteranceRef.current) {
        // Waiting for speech to begin
        if (isSpeech) {
          // FIX: Start recording IMMEDIATELY on first loud tick to avoid clipping
          // the start of the word. We validate later if it's a real utterance.
          isUtteranceValidRef.current = false;
          speechTicksRef.current = 1;
          silenceTicksRef.current = 0;
          
          // BARGE-IN TRIGGER: If AI is speaking and user interrupts
          if (isAIRespondingRef.current || isSpeaking) {
            handleBargeIn();
          }

          startUtteranceRecording(stream);
        }
      } else {
        // Currently recording utterance
        if (isSpeech) {
          speechTicksRef.current++;
          silenceTicksRef.current = 0;
          
          // Once we've had enough loud ticks, mark the utterance as valid for sending
          if (speechTicksRef.current >= VAD_SPEECH_ONSET_TICKS) {
            isUtteranceValidRef.current = true;
          }
        } else {
          silenceTicksRef.current++;
          
          // If it went quiet before we even hit onset ticks, it was just a click/noise
          if (!isUtteranceValidRef.current && silenceTicksRef.current > 2) {
            console.log("[VAD] False trigger (too short) — discarding");
            mediaRecorderRef.current?.stop();
            isRecordingUtteranceRef.current = false;
            return;
          }
          if (silenceTicksRef.current >= VAD_SILENCE_TICKS) {
            const dur = Date.now() - utteranceStartTimeRef.current;
            if (dur >= VAD_MIN_RECORDING_MS) {
              console.log(`[VAD] Silence detected after ${dur}ms — sending utterance`);
              stopUtteranceAndSend();
            } else {
              // Too short — discard and restart
              console.log("[VAD] Utterance too short, discarding");
              mediaRecorderRef.current?.stop();
              isRecordingUtteranceRef.current = false;
              silenceTicksRef.current = 0;
            }
          }
        }
      }
    }, VAD_POLL_MS);
  };

  // ── Utterance micro-session ───────────────────────────────────────────────────
  const startUtteranceRecording = (stream: MediaStream) => {
    if (isRecordingUtteranceRef.current) return;

    // Cross-browser mimeType selection:
    // Chrome/Edge → audio/webm;codecs=opus
    // Firefox     → audio/ogg;codecs=opus (or webm, depending on version)
    // Safari      → audio/mp4 (only format Safari's MediaRecorder supports)
    // Fallback    → let browser choose ('' = browser default)
    const MIME_CANDIDATES = [
      'audio/webm;codecs=opus',
      'audio/ogg;codecs=opus',
      'audio/mp4',
      'audio/webm',
    ];
    const mimeType = MIME_CANDIDATES.find(m => MediaRecorder.isTypeSupported(m)) || '';

    const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : {});
    mediaRecorderRef.current = recorder;
    audioChunksRef.current   = [];

    recorder.ondataavailable = (e) => { if (e.data.size > 0) audioChunksRef.current.push(e.data); };
    recorder.onstop = () => {
      if (!isUtteranceValidRef.current) {
        isRecordingUtteranceRef.current = false;
        return;
      }
      const blobType = recorder.mimeType || 'audio/webm';
      const blob = new Blob(audioChunksRef.current, { type: blobType });
      isRecordingUtteranceRef.current = false;
      sendAudioToBackend(blob);
    };

    recorder.start();
    isRecordingUtteranceRef.current = true;
    utteranceStartTimeRef.current   = Date.now();
  };

  const stopUtteranceAndSend = () => {
    // stopVADLoop(); // Keep VAD loop alive during the call
    // setIsListening(false);
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop(); // triggers onstop → sendAudioToBackend
    } else {
      isRecordingUtteranceRef.current = false;
    }
  };

  const handleBargeIn = () => {
    if (botConfig?.voice_barge_in_enabled && webSocketRef.current?.readyState === WebSocket.OPEN) {
      console.log("[Voice] Barge-in triggered!");
      // 1. Signal server to stop
      webSocketRef.current.send(JSON.stringify({ command: "interrupt" }));
      
      // 2. Kill local playback
      if (audioPlayerRef.current) {
        audioPlayerRef.current.pause();
        audioPlayerRef.current.src = "";
      }
      if (window.speechSynthesis) window.speechSynthesis.cancel();
      
      setIsSpeaking(false);
      isAIRespondingRef.current = false;
      setIsProcessing(false);
    }
  };

  // ── Backend call (WebSocket Migration) ─────────────────────────────────────────────
  const sendAudioToBackend = async (audioBlob: Blob) => {
    if (audioBlob.size < 100) return;
    if (!webSocketRef.current || webSocketRef.current.readyState !== WebSocket.OPEN) {
      console.warn("[Voice] WebSocket not ready for audio transmission");
      return;
    }

    setIsProcessing(true);
    isAIRespondingRef.current = true;
    onTranscript(""); 
    updateTranscript(""); 

    // Send binary audio first
    webSocketRef.current.send(audioBlob);
    
    // Command to process the sent audio
    webSocketRef.current.send(JSON.stringify({ 
      command: "process_audio" 
    }));
  };

  const playBase64Audio = (base64: string) => {
    if (!audioPlayerRef.current) return;
    try {
      audioPlayerRef.current.src = `data:audio/wav;base64,${base64}`;
      audioPlayerRef.current.play();
    } catch (err) { console.error("[Voice] Playback failed:", err); }
  };

  // ── Call lifecycle ────────────────────────────────────────────────────────────
  const startRecording = async () => {
    try {
      // 1. WebSocket Bridge setup
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsUrl = `${protocol}//${window.location.host}/api/proxy/api/voice/bridge?authtoken=${localStorage.getItem('token')}&bot_id=${botId}&trace_id=${traceIdRef.current}`;
      
      const ws = new WebSocket(wsUrl);
      webSocketRef.current = ws;

      ws.onopen = () => {
        console.log("[Voice] WebSocket Bridge opened");
        ws.send(JSON.stringify({ 
          command: "start", 
          bot_id: botId, 
          conversation_id: conversationIdRef.current 
        }));
      };

      ws.onmessage = async (event) => {
        if (event.data instanceof Blob) {
          // Binary audio from TTS
          console.log("[Voice] Binary audio chunk received");
          initAudioContext();
          const arrayBuffer = await event.data.arrayBuffer();
          if (audioPlayerRef.current) {
            const blob = new Blob([arrayBuffer], { type: 'audio/wav' });
            audioPlayerRef.current.src = URL.createObjectURL(blob);
            audioPlayerRef.current.play();
          }
          return;
        }

        const data = JSON.parse(event.data);
        console.log("[Voice] WS Message:", data.status);

        switch (data.status) {
          case "stt_complete":
            if (onSpeechProcessed) {
              onSpeechProcessed({ user_text: data.text, conversation_id: conversationIdRef.current, ai_text: null });
            }
            updateTranscript(data.text);
            break;
          case "tts_starting":
            setIsProcessing(false);
            setIsSpeaking(true);
            break;
          case "completed":
            isAIRespondingRef.current = false;
            setIsSpeaking(false);
            if (onSpeechProcessed) {
              onSpeechProcessed({ user_text: null, ai_text: data.full_text });
            }
            break;
          case "interrupted":
            console.log("[Voice] Server confirmed interruption");
            recordInterruption();
            break;
          case "error":
            toast.error(data.message || "Voice bridge error");
            isAIRespondingRef.current = false;
            setIsProcessing(false);
            break;
        }
      };

      ws.onclose = () => {
        console.log("[Voice] WebSocket Bridge closed");
        if (callStateRef.current === 'connected') stopCall();
      };

      // 2. Mic access
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        }
      });
      micStreamRef.current = stream; 
      setCallState('connected');
      setIsListening(true);
      setListeningStatus(true);

      // Fetch greeting with abort support
      const signal = voiceAbortRef.current?.signal;

      try {
        const response = await fetchWithAuth(`/api/proxy/api/voice/greeting?bot_id=${botId}`, { signal });
        if (response.ok && !signal?.aborted) {
          const data = await response.json();
          if (signal?.aborted) return;

          isAIRespondingRef.current = true;
          if (data.audio) {
            initAudioContext();
            playBase64Audio(data.audio);
          } else {
            speakText(data.text || "Hello! I am connected.", true);
            setTimeout(() => {
              if (!signal?.aborted) {
                isAIRespondingRef.current = false;
                if (callStateRef.current === 'connected' && micStreamRef.current) {
                  startVADLoop(micStreamRef.current);
                }
              }
            }, 2500);
          }
        }
      } catch (err: any) {
        if (
          err?.name === "AbortError" || 
          err === "Call ended by user" || 
          err?.message === "Call ended by user" ||
          (typeof err === "string" && err.includes("Call ended by user"))
        ) return;
        if (!signal?.aborted) {
          speakText("Hello! I am connected.", true);
          setTimeout(() => {
            if (!signal?.aborted) {
              isAIRespondingRef.current = false;
              if (callStateRef.current === 'connected' && micStreamRef.current) {
                startVADLoop(micStreamRef.current);
              }
            }
          }, 2000);
        }
      }
    } catch (err) {
      console.error("[Voice] Mic access error:", err);
      setCallState('idle');
      toast.error("Microphone access denied.");
    }
  };

  const startCall = async () => {
    // 0. Create new abort signal for the ENTIRE call session
    voiceAbortRef.current = new AbortController();
    
    setCallState('ringing');
    initAudioContext();
    playRingTone();

    const signal = voiceAbortRef.current.signal;

    try {
      const health = await fetchWithAuth("/api/proxy/api/voice/health", { signal }).catch(() => null);
      if (signal.aborted) return;
      if (!health || !health.ok) throw new Error("Voice services are currently offline.");
    } catch (err: any) {
      if (
        err?.name === "AbortError" || 
        err === "Call ended by user" || 
        err?.message === "Call ended by user" ||
        (typeof err === "string" && err.includes("Call ended by user"))
      ) return;
      toast.error(err.message || "Failed to reach voice services.");
      stopCall();
      return;
    }

    setTimeout(() => {
      if (!signal.aborted && callStateRef.current === 'ringing') {
        stopRingTone();
        startRecording();
      }
    }, 3000);
  };

  const stopCall = () => {
    console.log("[Voice] Ending call");
    
    // 1. Abort any pending network requests (Transcribe/Respond)
    // Pass a reason to suppress the browser's "signal is aborted without reason" console warning.
    if (voiceAbortRef.current) {
      voiceAbortRef.current.abort("Call ended by user");
      voiceAbortRef.current = null;
    }

    // 2. Kill all audio/speech activities
    stopRingTone();
    stopVADLoop();
    if (window.speechSynthesis) window.speechSynthesis.cancel();
    if (audioPlayerRef.current) {
      audioPlayerRef.current.pause();
      audioPlayerRef.current.src = "";
    }

    // 3. Discard in-progress recording
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.onstop = () => {};
      mediaRecorderRef.current.stop();
    }
    
    // 4. Release mic
    micStreamRef.current?.getTracks().forEach(t => t.stop());
    micStreamRef.current = null;

    // 5. Reset UI States
    isRecordingUtteranceRef.current = false;
    isAIRespondingRef.current       = false;
    setIsProcessing(false);
    setIsSpeaking(false);
    setIsListening(false);
    setListeningStatus(false);
    setCallState('idle');
    
    // 6. Close WebSocket
    if (webSocketRef.current) {
      webSocketRef.current.close();
      webSocketRef.current = null;
    }

    setTimeout(closeAudioContext, 500);
  };

  const toggleCall = () => (callState === 'idle' ? startCall() : stopCall());

  // ── TTS / Browser Synth ───────────────────────────────────────────────────────
  const sanitizeForSpeech = (text: string): string => {
    return text
      .replace(/#/g, "")                  // Remove markdown header symbols
      .replace(/\|/g, ", ")                // Replace table pipes with commas for natural pauses
      .replace(/---/g, " ")               // Replace table dividers with spaces
      .replace(/\*\*/g, "")               // Remove bold
      .replace(/\*/g, "")                 // Remove italics
      .replace(/\\/g, "")                 // Remove backslashes
      .replace(/\[([^\]]+)\]\([^\)]+\)/g, "$1") // Simplify links: [text](url) -> text
      .replace(/\n+/g, ". ")              // Replace newlines with pauses
      .replace(/\s+/g, " ")               // Normalize whitespace
      .trim();
  };

  const speakText = useCallback((text: string, force = false) => {
    if (!voiceEnabled && !force) return;
    if (!window.speechSynthesis) return;

    window.speechSynthesis.cancel();
    
    // Clean markdown and technical noise
    const cleanText = sanitizeForSpeech(text);
    if (!cleanText) return;

    const utterance = new SpeechSynthesisUtterance(cleanText);
    const voices    = window.speechSynthesis.getVoices();
    
    // Natural prosody adjustments
    utterance.rate  = 0.92; // Slightly slower for clarity (0.9 - 0.95 is ideal)
    utterance.pitch = 1.0;  // Natural pitch
    
    const preferred = voices.find(v =>
      (v.name.includes("Natural") || v.name.includes("Google") || v.name.includes("Premium")) &&
      v.lang.startsWith("en")
    ) || voices.find(v => v.lang.startsWith("en"));
    
    if (preferred) utterance.voice = preferred;
    
    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend   = () => setIsSpeaking(false);
    
    window.speechSynthesis.speak(utterance);
  }, [voiceEnabled]);

  const toggleVoice = () => {
    if (voiceEnabled && window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    setVoiceEnabled(v => !v);
  };
  const startListening = () => { if (recognitionRef.current && !isListening) { recognitionRef.current.start(); setIsListening(true); } };
  const stopListening  = () => { if (recognitionRef.current && isListening)  { recognitionRef.current.stop();  setIsListening(false); } };

  return {
    isListening,
    isSpeaking,
    isProcessing,
    callState,
    voiceEnabled,
    isMediaRecorderAvailable,
    toggleCall,
    toggleVoice,
    startListening,
    stopListening,
    speakText,
    isRecognitionAvailable,
  };
}
