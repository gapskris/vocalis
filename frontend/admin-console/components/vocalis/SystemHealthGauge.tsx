"use client";
import { ShieldCheck, Server, Zap, Activity } from 'lucide-react';
import { usePulse } from '@/app/context/PulseContext';

export default function SystemHealthGauge() {
  const { systemHealth } = usePulse();
  
  const percentage = systemHealth?.synergy || 99;
  const cpu = systemHealth?.cpu || 0;
  const memory = systemHealth?.memory || 0;
  const latency = systemHealth?.latency || 0;
  const throughput = systemHealth?.throughput || 0;

  const radius = 60;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (percentage / 100) * circumference;

  return (
    <div className="glass-card neon-emerald p-10 flex flex-col h-full group relative overflow-hidden">
      {/* Dynamic Background Glow */}
      <div className="absolute -bottom-20 -left-20 w-64 h-64 bg-emerald-600/10 blur-[100px] pointer-events-none"></div>

      <div className="flex items-center justify-between mb-8 relative z-10">
        <div>
          <div className="flex items-center gap-3 mb-2">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse shadow-[0_0_15px_rgba(16,185,129,0.8)]"></span>
            <h3 className="text-[10px] font-black uppercase tracking-[0.4em] text-emerald-400">Telemetry Health</h3>
          </div>
          <h2 className="text-3xl font-black text-white tracking-tighter uppercase leading-none italic">Node Integrity</h2>
        </div>
        <div className="w-14 h-14 rounded-2xl bg-emerald-600/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400 shadow-xl shadow-emerald-600/5">
           <Zap size={24} />
        </div>
      </div>

      <div className="flex-1 flex items-center justify-center relative">
        {/* Large Format Emerald Ring (Pic 3 Style) */}
        <div className="relative">
          <svg className="w-64 h-64 -rotate-90 drop-shadow-[0_0_30px_rgba(16,185,129,0.4)]">
            <circle
              cx="128"
              cy="128"
              r={radius}
              stroke="currentColor"
              strokeWidth="14"
              fill="transparent"
              className="text-white/5"
            />
            <circle
              cx="128"
              cy="128"
              r={radius}
              stroke="currentColor"
              strokeWidth="14"
              fill="transparent"
              strokeDasharray={circumference}
              style={{ strokeDashoffset: offset }}
              strokeLinecap="round"
              className="text-emerald-500 transition-all duration-1000 ease-out"
            />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-5xl font-black text-white tracking-tighter">{Math.round(percentage)}%</span>
            <span className="text-[10px] font-black text-emerald-500 uppercase tracking-widest mt-1">Synergy</span>
          </div>
        </div>
      </div>

      <div className="mt-10 grid grid-cols-2 gap-4 relative z-10">
         <div className="bg-white/[0.03] border border-white/5 p-5 rounded-3xl group-hover:border-emerald-500/20 transition-all duration-500">
            <div className="flex items-center justify-between mb-2">
               <Server size={14} className="text-emerald-400" />
               <span className="text-[10px] font-black text-emerald-400">{latency}ms</span>
            </div>
            <p className="text-[10px] font-black text-slate-500 uppercase tracking-widest">Latency</p>
         </div>
         <div className="bg-white/[0.03] border border-white/5 p-5 rounded-3xl group-hover:border-emerald-500/20 transition-all duration-500">
            <div className="flex items-center justify-between mb-2">
               <Activity size={14} className="text-emerald-400" />
               <span className="text-[10px] font-black text-emerald-400">{throughput}GB/s</span>
            </div>
            <p className="text-[10px] font-black text-slate-500 uppercase tracking-widest">Throughput</p>
         </div>
      </div>
    </div>
  );
}
