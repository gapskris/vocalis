"use client";
import React from 'react';
import { Network, Zap, ShieldCheck, Cpu } from 'lucide-react';

const nodes = [
  { id: 1, label: "Query Analysis", type: "primary" },
  { id: 2, label: "Data Structuring", type: "secondary" },
  { id: 3, label: "Pattern Identification", type: "secondary" },
  { id: 4, label: "Statistical Testing", type: "secondary" },
  { id: 5, label: "Inference Synthesis", type: "primary" }
];

export default function ReasoningTrace() {
  return (
    <div className="h-full glass-obsidian p-12 flex flex-col relative overflow-hidden group">
      {/* Neural Background Glow */}
      <div className="absolute top-1/2 left-0 w-32 h-[500px] bg-purple-600/10 blur-[80px] -translate-y-1/2 pointer-events-none"></div>

      <div className="flex items-center justify-between mb-16 relative z-10">
        <h2 className="text-[11px] font-black uppercase tracking-[0.6em] text-slate-300">Reasoning Trace</h2>
        <div className="w-1.5 h-1.5 rounded-full bg-purple-500 animate-pulse shadow-[0_0_10px_rgba(168,85,247,0.8)]"></div>
      </div>

      <div className="flex-1 relative space-y-14 z-10">
        {/* Shimmering Vertical Connector */}
        <div className="absolute left-6 top-4 bottom-4 w-px bg-gradient-to-b from-purple-500/40 via-blue-500/40 to-purple-500/40 opacity-30"></div>
        
        {nodes.map((node, idx) => (
          <div key={node.id} className="flex items-center gap-10 group/node animate-trace" style={{ animationDelay: `${idx * 0.15}s` }}>
            <div className="relative">
               {/* Glowing Sphere (Pic 2 Standard) */}
               <div className={`w-12 h-12 rounded-full flex items-center justify-center transition-all duration-700 relative z-10 ${node.type === 'primary' ? 'bg-purple-600/20 border-2 border-purple-400/50 shadow-[0_0_30px_rgba(168,85,247,0.4)]' : 'bg-blue-600/10 border border-blue-500/30 shadow-[0_0_20px_rgba(59,130,246,0.2)]'}`}>
                  <div className={`w-2 h-2 rounded-full ${node.type === 'primary' ? 'bg-white shadow-[0_0_10px_#fff]' : 'bg-blue-400 shadow-[0_0_8px_rgba(59,130,246,1)]'}`}></div>
               </div>
               
               {/* Outer Expansion Aura */}
               <div className="absolute inset-0 rounded-full border border-purple-500/10 scale-150 animate-ping opacity-20 group-hover/node:opacity-40 transition-opacity"></div>
            </div>
            
            <div className="flex flex-col">
               <p className="text-[11px] font-black uppercase tracking-[0.2em] text-slate-500 group-hover/node:text-purple-400 transition-colors">Node {node.id}:</p>
               <h4 className="text-sm font-black text-white italic tracking-tight opacity-70 group-hover/node:opacity-100 transition-opacity whitespace-nowrap">{node.label}</h4>
            </div>
          </div>
        ))}
      </div>

      <div className="mt-auto pt-10 relative z-10 border-t border-white/5">
         <div className="flex items-center gap-4 bg-purple-500/5 border border-purple-500/10 p-5 rounded-3xl">
            <Cpu size={18} className="text-purple-500" />
            <div className="flex flex-col">
               <span className="text-[10px] font-black text-slate-500 uppercase tracking-widest">Neural Load</span>
               <span className="text-xs font-black text-white">428 Tflops Synchronized</span>
            </div>
         </div>
      </div>
    </div>
  );
}
