"use client";
import Link from 'next/link';
import { Sparkles, ShieldCheck, ChevronRight, Cpu, LayoutGrid, Globe } from 'lucide-react';

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#02040a] relative overflow-hidden flex items-center justify-center p-8 lg:p-24 selection:bg-blue-500/30">
      
      {/* Narrative Background */}
      <div className="absolute top-[-10%] left-[-5%] w-[60%] h-[60%] bg-blue-600/10 rounded-full blur-[140px] animate-pulse"></div>
      <div className="absolute bottom-[-10%] right-[-5%] w-[40%] h-[40%] bg-indigo-600/5 rounded-full blur-[120px]"></div>
      
      <div className="max-w-7xl w-full grid grid-cols-1 lg:grid-cols-2 gap-24 items-center relative z-10">
        
        {/* Left: Institutional Narrative */}
        <div className="space-y-12 animate-in fade-in slide-in-from-left-12 duration-1000">
          <div className="flex items-center gap-5">
            <div className="w-14 h-14 rounded-2xl bg-blue-600 glow-cobalt flex items-center justify-center shadow-2xl">
              <Sparkles className="text-white w-8 h-8" />
            </div>
            <div>
              <h2 className="text-3xl font-black text-white tracking-tighter uppercase leading-none">Vocalis</h2>
              <p className="text-[10px] font-black uppercase tracking-[0.4em] text-blue-400 mt-1">Institutional AI</p>
            </div>
          </div>

          <div className="space-y-6">
            <h1 className="text-6xl lg:text-7xl font-black tracking-tighter text-white leading-[0.95]">
              Autonomous <br />
              <span className="text-blue-500 italic">Orchestration.</span>
            </h1>
            <p className="text-xl text-slate-400 font-medium leading-relaxed max-w-lg">
              The premium generative engine for perpetual organizational intelligence. Architecting the future of institutional-grade AI interaction.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-center gap-6 pt-4">
            <Link href="/login" className="w-full sm:w-auto">
              <button className="w-full px-10 py-6 bg-blue-600 hover:bg-blue-500 text-white rounded-[1.5rem] text-xs font-black uppercase tracking-[0.4em] transition-all shadow-2xl shadow-blue-600/30 flex items-center justify-center gap-3 group">
                Initialize Access <ChevronRight size={18} className="group-hover:translate-x-1 transition-transform" />
              </button>
            </Link>
            <Link href="/signup" className="w-full sm:w-auto">
              <button className="w-full px-10 py-6 glass-obsidian border border-white/10 hover:border-blue-500/30 text-white rounded-[1.5rem] text-xs font-black uppercase tracking-[0.4em] transition-all flex items-center justify-center gap-3">
                Authorize Node
              </button>
            </Link>
          </div>

          <div className="flex items-center gap-10 pt-12 opacity-30 border-t border-white/5">
             <div className="flex flex-col">
                <span className="text-[10px] font-black text-white uppercase tracking-widest mb-1">Status</span>
                <span className="text-xs font-bold text-emerald-400 flex items-center gap-2">
                   <div className="w-1.5 h-1.5 rounded-full bg-emerald-500"></div> Grid Active
                </span>
             </div>
             <div className="w-px h-8 bg-white/10"></div>
             <div className="flex flex-col">
                <span className="text-[10px] font-black text-white uppercase tracking-widest mb-1">Version</span>
                <span className="text-xs font-black text-slate-400">2.0.4 - Institutional</span>
             </div>
          </div>
        </div>

        {/* Right: Premium Visualization */}
        <div className="relative group perspective-1000 animate-in fade-in slide-in-from-right-12 duration-1000 delay-300">
           {/* Visual Frame */}
           <div className="relative rounded-[4rem] overflow-hidden border border-white/5 shadow-2xl transition-transform duration-700 group-hover:scale-[1.02] active:scale-100">
              <img 
                src="/vocalis_institutional_hero_1776850191093.png" 
                alt="Vocalis Nexus" 
                className="w-full h-full object-cover transition-transform duration-1000 group-hover:scale-110"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-[#02040a] via-transparent to-transparent opacity-60"></div>
           </div>

           {/* Floating Badges */}
           <div className="absolute -top-10 -right-10 glass-obsidian p-8 rounded-[2.5rem] border border-white/10 shadow-2xl backdrop-blur-2xl animate-bounce duration-[3000ms]">
              <Cpu size={32} className="text-blue-400" />
           </div>
           
           <div className="absolute -bottom-10 -left-10 glass-obsidian p-10 rounded-[3rem] border border-white/10 shadow-2xl backdrop-blur-3xl">
              <div className="flex items-center gap-4">
                 <ShieldCheck size={24} className="text-blue-500" />
                 <div className="pr-4">
                    <p className="text-[9px] font-black uppercase tracking-widest text-slate-500 leading-none mb-1">Sovereign Link</p>
                    <p className="text-xs font-black text-white uppercase leading-none">Security Verified</p>
                 </div>
              </div>
           </div>
        </div>

      </div>

      {/* Grid Background Lines (Institutional Tech Style) */}
      <div className="absolute inset-0 pointer-events-none opacity-[0.03] select-none">
         <div className="absolute inset-0 bg-[linear-gradient(to_right,#808080_1px,transparent_1px),linear-gradient(to_bottom,#808080_1px,transparent_1px)] bg-[size:100px_100px]"></div>
      </div>
    </div>
  );
}
