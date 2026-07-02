import { useState, useRef, useEffect, useCallback } from "react";

interface UseVoiceProps {
  botId: string;
  baseUrl: string;
  onTranscript: (text: string) => void;
  onSpeechProcessed?: (result: any) => void;
}

const VAD_POLL_MS = 100;
const VAD_AMPLITUDE_THRESHOLD = 35;
const VAD_SPEECH_ONSET_TICKS = 2;
const VAD_SILENCE_TICKS = 15;
const VAD_MIN_RECORDING_MS = 500;
const MAX_RECORDING_MS = 15000;

export function useVoice({ botId, baseUrl, onTranscript, onSpeechProcessed }: UseVoiceProps) {
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [callState, _setCallState] = useState<'idle' | 'ringing' | 'connected' | 'error'>('idle');
  const callStateRef = useRef(callState);
  
  const setCallState = (s: typeof callState) => {
    callStateRef.current = s;
    _setCallState(s);
  };

  const micStreamRef = useRef<MediaStream | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const audioPlayerRef = useRef<HTMLAudioElement | null>(null);
  
  const audioContextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const micSourceRef = useRef<MediaStreamAudioSourceNode | null>(null);
  const vadIntervalRef = useRef<any>(null);
  const ringOscillatorRef = useRef<OscillatorNode | null>(null);
  const voiceAbortRef = useRef<AbortController | null>(null);
  
  const conversationIdStorageKey = `vocalis:widget:${botId}:conv_id`;
  const conversationIdRef = useRef<string | null>(null);

  // Load from sessionStorage on init
  useEffect(() => {
    if (typeof window !== "undefined") {
      const saved = sessionStorage.getItem(conversationIdStorageKey);
      if (saved) conversationIdRef.current = saved;
    }
  }, [conversationIdStorageKey]);

  // Helper to update and persist conversationId
  const updateConversationId = (id: string | null) => {
    conversationIdRef.current = id;
    if (typeof window !== "undefined") {
      if (id) sessionStorage.setItem(conversationIdStorageKey, id);
      else sessionStorage.removeItem(conversationIdStorageKey);
    }
  };

  const isRecordingUtteranceRef = useRef(false);
  const utteranceStartTimeRef = useRef(0);
  const silenceTicksRef = useRef(0);
  const speechTicksRef = useRef(0);
  const isAIRespondingRef = useRef(false);
  const isUtteranceValidRef = useRef(false);

  useEffect(() => {
    if (typeof window !== "undefined") {
      audioPlayerRef.current = new Audio();
      audioPlayerRef.current.onplay = () => setIsSpeaking(true);
      audioPlayerRef.current.onended = () => {
        setIsSpeaking(false);
        isAIRespondingRef.current = false;
        if (callStateRef.current === 'connected' && micStreamRef.current) {
          setIsListening(true);
          startVADLoop(micStreamRef.current);
        }
      };
    }
  }, []);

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

  const stopRingTone = () => {
    try { ringOscillatorRef.current?.stop(); ringOscillatorRef.current?.disconnect(); } catch {}
    ringOscillatorRef.current = null;
  };

  const playRingTone = () => {
    try {
      stopRingTone();
      initAudioContext();
      if (!audioContextRef.current) return;
      const ctx = audioContextRef.current;
      const osc1 = ctx.createOscillator();
      const osc2 = ctx.createOscillator();
      const gain = ctx.createGain();
      osc1.frequency.value = 440;
      osc2.frequency.value = 480;
      gain.gain.value = 0;
      osc1.connect(gain); osc2.connect(gain); gain.connect(ctx.destination);
      osc1.start(); osc2.start();
      ringOscillatorRef.current = osc1;
      
      const pulse = (t: number) => {
        gain.gain.setTargetAtTime(0.3, t, 0.05);
        gain.gain.setTargetAtTime(0, t + 2.0, 0.05);
      };
      pulse(ctx.currentTime);
      const iv = setInterval(() => {
        callStateRef.current === 'ringing' && audioContextRef.current ? pulse(audioContextRef.current.currentTime) : clearInterval(iv);
      }, 4000);
    } catch {}
  };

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

    if (micSourceRef.current) {
      try { micSourceRef.current.disconnect(); } catch {}
      micSourceRef.current = null;
    }

    const source = audioContextRef.current.createMediaStreamSource(stream);
    const analyser = audioContextRef.current.createAnalyser();
    analyser.fftSize = 256;
    source.connect(analyser);
    micSourceRef.current = source;
    analyserRef.current = analyser;

    const dataArray = new Uint8Array(analyser.frequencyBinCount);
    silenceTicksRef.current = 0;
    speechTicksRef.current = 0;

    vadIntervalRef.current = setInterval(() => {
      if (callStateRef.current !== 'connected') {
        if (isRecordingUtteranceRef.current) stopUtteranceAndSend();
        stopVADLoop();
        return;
      }

      analyser.getByteFrequencyData(dataArray);
      const avg = dataArray.reduce((a, b) => a + b, 0) / dataArray.length;
      const isSpeech = avg > VAD_AMPLITUDE_THRESHOLD;

      // Barge-in Logic: If bot is speaking and user starts talking
      if (isAIRespondingRef.current && isSpeech) {
        speechTicksRef.current++;
        if (speechTicksRef.current >= VAD_SPEECH_ONSET_TICKS) {
          console.log("🌊 [Barge-In] Interrupting AI response...");
          if (audioPlayerRef.current) {
            audioPlayerRef.current.pause();
            audioPlayerRef.current.src = "";
          }
          if (voiceAbortRef.current) {
            voiceAbortRef.current.abort();
          }
          isAIRespondingRef.current = false;
          setIsSpeaking(false);
          speechTicksRef.current = 0;
          // Resume listening loop safely
        }
      }

      if (!isRecordingUtteranceRef.current) {
        if (isSpeech) {
          isUtteranceValidRef.current = false;
          speechTicksRef.current = 1;
          silenceTicksRef.current = 0;
          startUtteranceRecording(stream);
        }
      } else {
        const dur = Date.now() - utteranceStartTimeRef.current;
        if (dur > MAX_RECORDING_MS) {
          stopUtteranceAndSend();
          return;
        }

        if (isSpeech) {
          speechTicksRef.current++;
          silenceTicksRef.current = 0;
          if (speechTicksRef.current >= VAD_SPEECH_ONSET_TICKS) {
            isUtteranceValidRef.current = true;
          }
        } else {
          silenceTicksRef.current++;
          if (!isUtteranceValidRef.current && silenceTicksRef.current > 2) {
            mediaRecorderRef.current?.stop();
            isRecordingUtteranceRef.current = false;
            return;
          }
          if (silenceTicksRef.current >= VAD_SILENCE_TICKS) {
            if (dur >= VAD_MIN_RECORDING_MS) {
              stopUtteranceAndSend();
            } else {
              mediaRecorderRef.current?.stop();
              isRecordingUtteranceRef.current = false;
              silenceTicksRef.current = 0;
            }
          }
        }
      }
    }, VAD_POLL_MS);
  };

  const startUtteranceRecording = (stream: MediaStream) => {
    if (isRecordingUtteranceRef.current) return;
    const mimeType = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4', 'audio/webm'].find(m => MediaRecorder.isTypeSupported(m)) || '';
    const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : {});
    mediaRecorderRef.current = recorder;
    audioChunksRef.current = [];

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
    utteranceStartTimeRef.current = Date.now();
  };

  const stopUtteranceAndSend = () => {
    stopVADLoop();
    setIsListening(false);
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    } else {
      isRecordingUtteranceRef.current = false;
    }
  };

  const sendAudioToBackend = async (audioBlob: Blob) => {
    if (audioBlob.size < 100) {
      if (callStateRef.current === 'connected' && micStreamRef.current) {
        setIsListening(true);
        startVADLoop(micStreamRef.current);
      }
      return;
    }

    setIsProcessing(true);
    isAIRespondingRef.current = true;
    
    voiceAbortRef.current = new AbortController();
    const signal = voiceAbortRef.current.signal;

    try {
      const formData = new FormData();
      if (conversationIdRef.current) formData.append("conversation_id", conversationIdRef.current);
      
      const ext = (audioBlob.type.includes('webm')) ? 'webm' : (audioBlob.type.includes('mp4')) ? 'mp4' : 'wav';
      formData.append("audio", audioBlob, `user_speech.${ext}`);

      // Call unified Public Voice Endpoint
      const response = await fetch(`${baseUrl}/api/public/bots/${botId}/voice`, { 
        method: "POST", body: formData, signal 
      });
      if (!response.ok) throw new Error("Voice processing failed");
      const result = await response.json();
      
      if (result.conversation_id) {
        updateConversationId(result.conversation_id.toString());
      }

      if (!result.user_text && !result.ai_text) {
        isAIRespondingRef.current = false;
        if (!signal.aborted && callStateRef.current === 'connected' && micStreamRef.current) {
          setIsListening(true);
          startVADLoop(micStreamRef.current);
        }
        return;
      }

      if (onSpeechProcessed) {
        // We simulate a two-step process to UI for immediate transcription text
        onSpeechProcessed({ user_text: result.user_text });
        setTimeout(() => {
          onSpeechProcessed({ ai_text: result.ai_text, audio: result.audio, source: result.source });
        }, 100);
      }

      if (result.audio && !signal.aborted) {
        initAudioContext();
        if (audioPlayerRef.current) {
          audioPlayerRef.current.src = `data:audio/wav;base64,${result.audio}`;
          audioPlayerRef.current.play();
        }
      } else {
        isAIRespondingRef.current = false;
        if (callStateRef.current === 'connected' && micStreamRef.current) {
          setIsListening(true);
          startVADLoop(micStreamRef.current);
        }
      }
    } catch (err: any) {
      isAIRespondingRef.current = false;
      if (callStateRef.current === 'connected' && micStreamRef.current) {
        setIsListening(true);
        startVADLoop(micStreamRef.current);
      }
    } finally {
      setIsProcessing(false);
    }
  };

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
      });
      micStreamRef.current = stream; 
      setCallState('connected');
      setIsListening(true);
      
      voiceAbortRef.current = new AbortController();
      const signal = voiceAbortRef.current.signal;

      try {
        const response = await fetch(`${baseUrl}/api/public/bots/${botId}/voice/greeting`, { signal });
        if (response.ok && !signal.aborted) {
          const data = await response.json();
          isAIRespondingRef.current = true;
          
          if (onSpeechProcessed && data.text) {
             onSpeechProcessed({ ai_text: data.text });
          }

          if (data.audio) {
            initAudioContext();
            if (audioPlayerRef.current) {
               audioPlayerRef.current.src = `data:audio/wav;base64,${data.audio}`;
               audioPlayerRef.current.play();
            }
          } else {
            isAIRespondingRef.current = false;
            if (callStateRef.current === 'connected' && micStreamRef.current) {
              startVADLoop(micStreamRef.current);
            }
          }
        } else {
            throw new Error("Greeting failed");
        }
      } catch (err) {
        isAIRespondingRef.current = false;
        if (callStateRef.current === 'connected' && micStreamRef.current) {
          startVADLoop(micStreamRef.current);
        }
      }
    } catch (err) {
      setCallState('error');
    }
  };

  const startCall = async () => {
    voiceAbortRef.current = new AbortController();
    setCallState('ringing');
    initAudioContext();
    playRingTone();

    setTimeout(() => {
      if (callStateRef.current === 'ringing') {
        stopRingTone();
        startRecording();
      }
    }, 2000);
  };

  const stopCall = () => {
    if (voiceAbortRef.current) {
      voiceAbortRef.current.abort();
      voiceAbortRef.current = null;
    }
    stopRingTone();
    stopVADLoop();
    if (audioPlayerRef.current) {
      audioPlayerRef.current.pause();
      audioPlayerRef.current.src = "";
    }
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.onstop = () => {};
      mediaRecorderRef.current.stop();
    }
    micStreamRef.current?.getTracks().forEach(t => t.stop());
    micStreamRef.current = null;
    isRecordingUtteranceRef.current = false;
    isAIRespondingRef.current = false;
    setIsProcessing(false);
    setIsSpeaking(false);
    setIsListening(false);
    setCallState('idle');
  };

  const toggleCall = () => (callState === 'idle' ? startCall() : stopCall());

  return { callState, isListening, isProcessing, toggleCall, conversationIdRef, updateConversationId };
}
