'use client';
import React, { useState, useEffect } from 'react';
import { Waveform, Activity, Mic2, MessageSquare } from 'lucide-react';

interface ASRStreamingTileProps {
  currentTranscript?: string;
  isListening?: boolean;
}

export default function ASRStreamingTile({ currentTranscript = "", isListening = false }: ASRStreamingTileProps) {
  const [pulse, setPulse] = useState(0);

  // Simulated audio pulse for visual flair when listening
  useEffect(() => {
    if (!isListening) {
      setPulse(0);
      return;
    }
    const interval = setInterval(() => {
      setPulse(Math.random() * 100);
    }, 150);
    return () => clearInterval(interval);
  }, [isListening]);

  return (
    <div className="glass-card rounded-[2rem] p-8 h-full flex flex-col relative overflow-hidden group">
      {/* Dynamic Waveform Background */}
      <div className="absolute inset-0 opacity-10 pointer-events-none">
        <div className="flex items-end justify-center gap-1 h-full pb-4">
          {[...Array(20)].map((_, i) => (
            <div 
              key={i} 
              className="w-1 bg-emerald-500 rounded-full transition-all duration-300"
              style={{ 
                height: isListening ? `${20 + Math.random() * 60}%` : '5%',
                opacity: isListening ? 0.8 : 0.2
              }}
            />
          ))}
        </div>
      </div>

      <div className="flex items-center justify-between mb-6 relative z-10">
        <div className="flex items-center gap-3">
          <div className={`w-10 h-10 rounded-xl flex items-center justify-center transition-all ${isListening ? 'bg-emerald-500/20 text-emerald-400 shadow-[0_0_20px_rgba(16,185,129,0.3)]' : 'bg-white/5 text-slate-500'}`}>
            <Mic2 size={20} className={isListening ? 'animate-pulse' : ''} />
          </div>
          <div>
            <h4 className="text-sm font-black text-white tracking-widest uppercase">Streaming ASR</h4>
            <p className="text-[10px] font-black text-slate-500 uppercase tracking-[0.2em]">User Pulse: {isListening ? 'Active' : 'Idle'}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
           <span className="text-[10px] font-black text-emerald-500 uppercase tracking-widest">Live</span>
           <div className={`w-2 h-2 rounded-full ${isListening ? 'bg-emerald-500 shadow-[0_0_10px_rgba(16,185,129,0.8)]' : 'bg-slate-700'}`}></div>
        </div>
      </div>

      <div className="flex-1 bg-black/40 rounded-2xl border border-white/5 p-5 relative z-10 group-hover:border-emerald-500/30 transition-all flex flex-col justify-center">
        {currentTranscript ? (
          <p className="text-lg font-black text-emerald-400/90 italic leading-tight tracking-tighter animate-in fade-in slide-in-from-left-4 duration-300">
            "{currentTranscript}..."
          </p>
        ) : (
          <div className="flex flex-col items-center justify-center opacity-30">
             <MessageSquare size={32} className="text-slate-600 mb-2" />
             <p className="text-[10px] font-black text-slate-500 uppercase tracking-widest">Waiting for Speech Input</p>
          </div>
        )}
      </div>

      <div className="mt-4 flex items-center justify-between relative z-10 px-1">
        <div className="flex gap-1">
          <div className="w-1 h-1 rounded-full bg-emerald-500/40"></div>
          <div className="w-1 h-1 rounded-full bg-emerald-500/40"></div>
          <div className="w-1 h-1 rounded-full bg-emerald-500/40"></div>
        </div>
        <p className="text-[9px] font-black text-slate-600 uppercase tracking-[0.3em]">Whisper-Turbo v3.1</p>
      </div>
    </div>
  );
}
