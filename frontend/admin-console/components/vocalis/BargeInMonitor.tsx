'use client';
import React, { useState, useEffect } from 'react';
import { Zap, AlertCircle, Activity, SkipForward } from 'lucide-react';

interface BargeInMonitorProps {
  interruptionCount?: number;
  lastInterruptionTime?: string | null;
}

export default function BargeInMonitor({ interruptionCount = 0, lastInterruptionTime = null }: BargeInMonitorProps) {
  const [isAnimating, setIsAnimating] = useState(false);

  // Trigger animation when count increases
  useEffect(() => {
    if (interruptionCount > 0) {
      setIsAnimating(true);
      const timer = setTimeout(() => setIsAnimating(false), 2000);
      return () => clearTimeout(timer);
    }
  }, [interruptionCount]);

  return (
    <div className="glass-card rounded-[2rem] p-8 h-full flex flex-col relative overflow-hidden group">
      {/* Background Interruption Pulse */}
      <div className={`absolute inset-0 bg-blue-500/5 transition-opacity duration-1000 ${isAnimating ? 'opacity-100 animate-pulse' : 'opacity-0'}`}></div>

      <div className="flex items-center justify-between mb-8 relative z-10">
        <div className="flex items-center gap-3">
          <div className={`w-12 h-12 rounded-2xl flex items-center justify-center transition-all ${isAnimating ? 'bg-blue-500 text-white shadow-[0_0_30px_rgba(59,130,124,0.5)]' : 'bg-blue-500/10 text-blue-400'}`}>
            <Zap size={24} className={isAnimating ? 'animate-bounce' : ''} />
          </div>
          <div>
            <h4 className="text-sm font-black text-white tracking-widest uppercase italic">Barge-in Logic</h4>
            <p className="text-[10px] font-black text-slate-500 uppercase tracking-[0.2em]">Interruption Telemetry</p>
          </div>
        </div>
        <div className="w-12 h-12 rounded-full border border-white/5 flex items-center justify-center relative">
           <Activity size={18} className="text-blue-500/30" />
           {isAnimating && (
             <div className="absolute inset-0 rounded-full border-t-2 border-blue-500 animate-spin"></div>
           )}
        </div>
      </div>

      <div className="flex-1 flex flex-col items-center justify-center relative z-10">
        <div className="text-6xl font-black text-white tracking-tighter italic mb-2 relative">
          {interruptionCount}
          {isAnimating && (
            <span className="absolute -top-4 -right-8 text-xs font-black text-blue-400 uppercase tracking-widest animate-out fade-out slide-out-to-top-4 duration-1000">
              Interrupted
            </span>
          )}
        </div>
        <p className="text-[10px] font-black text-blue-500 uppercase tracking-[0.4em]">Total Interventions</p>
      </div>

      <div className="mt-8 bg-black/40 rounded-2xl border border-white/5 p-4 relative z-10">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <SkipForward size={14} className="text-slate-500" />
            <span className="text-[10px] font-black text-slate-500 uppercase tracking-widest">Last Event</span>
          </div>
          <span className="text-[10px] font-mono text-blue-400 font-bold uppercase">
            {lastInterruptionTime ? lastInterruptionTime : 'No Events Detected'}
          </span>
        </div>
      </div>

      {/* Decorative Node Line */}
      <div className="absolute bottom-0 left-0 w-full h-[1px] bg-gradient-to-r from-transparent via-blue-500/20 to-transparent"></div>
    </div>
  );
}
