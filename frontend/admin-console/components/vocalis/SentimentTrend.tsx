"use client";
import React from 'react';
import { 
  AreaChart, 
  Area, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer 
} from 'recharts';
import { Activity, TrendingUp } from 'lucide-react';

const data = [
  { name: 'Node 1', sentiment: 45 },
  { name: 'Node 2', sentiment: 52 },
  { name: 'Node 3', sentiment: 48 },
  { name: 'Node 4', sentiment: 70 },
  { name: 'Node 5', sentiment: 61 },
  { name: 'Node 6', sentiment: 85 },
  { name: 'Node 7', sentiment: 88 }
];

export default function SentimentTrend() {
  return (
    <div className="glass-card neon-purple p-10 flex flex-col h-full group relative overflow-hidden">
      {/* Decorative Gradient Overlay */}
      <div className="absolute top-0 right-0 w-64 h-64 bg-purple-600/5 blur-[100px] -mr-32 -mt-32 pointer-events-none"></div>
      
      <div className="flex items-center justify-between mb-10 relative z-10">
        <div>
          <div className="flex items-center gap-3 mb-2">
            <span className="w-2.5 h-2.5 rounded-full bg-purple-500 animate-pulse shadow-[0_0_15px_rgba(168,85,247,0.8)]"></span>
            <h3 className="text-[10px] font-black uppercase tracking-[0.4em] text-purple-400">Intelligence Stream (Sync)</h3>
          </div>
          <h2 className="text-3xl font-black text-white tracking-tighter uppercase leading-none italic">Sentiment Analysis Trend</h2>
        </div>
        <div className="text-right">
          <div className="text-5xl font-black text-white tracking-tighter mb-1 select-none flex items-center gap-4">
             <span className="text-glow-purple">88</span>
             <div className="flex flex-col text-left">
                <span className="text-xs text-emerald-400 font-black tracking-widest flex items-center gap-1">
                   <TrendingUp size={12} /> +12.4%
                </span>
                <span className="text-[9px] text-slate-600 font-black uppercase tracking-widest">Growth Vector</span>
             </div>
          </div>
        </div>
      </div>

      <div className="flex-1 min-h-[220px] relative">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 20, right: 30, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id="purpleGlow" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#a855f7" stopOpacity={0.3}/>
                <stop offset="95%" stopColor="#a855f7" stopOpacity={0}/>
              </linearGradient>
              <filter id="neonBlur" x="-20%" y="-20%" width="140%" height="140%">
                <feGaussianBlur in="SourceGraphic" stdDeviation="6" result="blur" />
                <feMerge>
                  <feMergeNode in="blur" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>
            </defs>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="rgba(255,255,255,0.03)" />
            <XAxis dataKey="name" hide />
            <YAxis hide />
            <Tooltip 
              contentStyle={{ 
                background: 'rgba(1, 2, 4, 0.95)', 
                border: '1px solid rgba(168, 85, 247, 0.4)',
                borderRadius: '1.5rem',
                fontSize: '10px',
                fontWeight: '900',
                color: '#fff',
                textTransform: 'uppercase'
              }} 
            />
            <Area 
              type="monotone" 
              dataKey="sentiment" 
              stroke="#ec4899" 
              strokeWidth={5}
              fillOpacity={1} 
              fill="url(#purpleGlow)" 
              filter="url(#neonBlur)"
              animationDuration={2500}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-8 flex items-center justify-between border-t border-white/5 pt-10">
        <div className="flex items-center gap-4">
           <div className="w-12 h-12 rounded-2xl bg-purple-500/10 flex items-center justify-center text-purple-400 group-hover:scale-105 transition-transform duration-500 shadow-lg shadow-purple-500/10 border border-purple-500/20">
              <Activity size={20} />
           </div>
           <div>
              <p className="text-[10px] font-black text-slate-600 uppercase tracking-[0.3em]">Institutional Aggregate</p>
              <p className="text-sm font-black text-white tracking-widest italic opacity-70">42,842 Neural Nodes Parsed</p>
           </div>
        </div>
        <div className="text-[9px] font-black text-slate-800 uppercase tracking-[0.5em]">V-CORE TELEMETRY SYNC</div>
      </div>
    </div>
  );
}
