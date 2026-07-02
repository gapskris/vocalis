'use client';
import { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { useVocalisOps } from '@/hooks/useVocalisOps';
import SentimentTrend from '@/components/vocalis/SentimentTrend';
import SystemHealthGauge from '@/components/vocalis/SystemHealthGauge';
import ActionLedger from '@/components/vocalis/ActionLedger';
import BotFleetCommand from '@/components/vocalis/BotFleetCommand';
import AccuracyMatrix from '@/components/vocalis/AccuracyMatrix';
import ComplianceHub from '@/components/vocalis/AuditHub'; 
import ASRStreamingTile from '@/components/vocalis/ASRStreamingTile';
import BargeInMonitor from '@/components/vocalis/BargeInMonitor';
import PIIPurgeUtility from '@/components/vocalis/PIIPurgeUtility';
import { usePulse } from '../context/PulseContext';
import { useRouter } from 'next/navigation';
import { 
  Activity, 
  ShieldAlert, 
  Terminal, 
  Cpu, 
  LayoutGrid,
  ChevronRight
} from 'lucide-react';

export default function DashboardPage() {
  const router = useRouter();
  const { user } = useAuth();
  const { 
    loading, 
    bots, 
    tenantMetrics, 
    isSuperAdmin, 
  } = useVocalisOps();

  const { 
    currentTranscript, 
    interruptionCount, 
    lastInterruptionTime, 
    isListening 
  } = usePulse();

  const [activeHub, setActiveHub] = useState<'ops' | 'audit' | 'accuracy' | 'bots'>('ops');

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] gap-4">
        <div className="w-12 h-12 border-4 border-blue-600/20 border-t-blue-600 rounded-full animate-spin shadow-[0_0_20px_rgba(37,99,235,0.4)]"></div>
        <p className="text-[11px] font-black uppercase tracking-[0.5em] text-slate-500 animate-pulse">Syncing Institutional Grid...</p>
      </div>
    );
  }

  return (
    <div className="p-10 lg:p-14 space-y-10 animate-in fade-in duration-1000 neural-bg min-h-screen relative overflow-hidden">
      
      {/* Header & Identity: Premium Minimalist */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-8 relative z-10">
        <div>
          <div className="flex items-center gap-3 mb-3">
            <div className="w-2.5 h-2.5 rounded-full bg-blue-500 shadow-[0_0_15px_rgba(59,130,246,0.8)] animate-pulse"></div>
            <span className="text-[11px] font-black uppercase tracking-[0.4em] text-blue-400">Node Status: Primary (Synchronized)</span>
          </div>
          <h1 className="text-5xl font-black tracking-tighter text-white uppercase italic">
            {isSuperAdmin ? 'Platform Nexus' : `Welcome, ${user?.name || 'Operator'}`}
          </h1>
          <p className="text-slate-500 font-bold text-xl mt-2 tracking-tight opacity-60">
            Institutional Intelligence & Orchestration Console.
          </p>
        </div>

        {/* Plan & Credits: Obsidian Card */}
        {!isSuperAdmin && (
          <div className="flex items-center gap-6 p-6 rounded-[2.5rem] glass-obsidian border border-white/5 shadow-2xl">
            <div className="px-6 border-r border-white/10 text-center">
              <p className="text-[10px] font-black uppercase tracking-widest text-slate-600 mb-1">Compute Tier</p>
              <p className="text-md font-black text-white italic">INSTITUTIONAL</p>
            </div>
            <div className="px-6 text-center">
              <p className="text-[10px] font-black uppercase tracking-widest text-slate-600 mb-1">Grid Credits</p>
              <p className="text-lg font-black text-blue-400 text-glow-cobalt">⭐ 1,200</p>
            </div>
          </div>
        )}
      </div>

      {/* Hub Orchestrator: High-Fidelity Tabs */}
      <div className="flex items-center gap-3 p-2 rounded-[2rem] glass-obsidian w-fit border border-white/5 relative z-10 shadow-2xl">
        {[
          { id: 'ops', label: 'Operations Hub', icon: <Activity size={16} /> },
          { id: 'bots', label: 'Bots Fleet', icon: <Cpu size={16} /> },
          { id: 'accuracy', label: 'Accuracy Hub', icon: <Terminal size={16} /> },
          { id: 'audit', label: 'Compliance Hub', icon: <ShieldAlert size={16} /> }
        ].map(hub => (
          <button
            key={hub.id}
            onClick={() => setActiveHub(hub.id as any)}
            className={`flex items-center gap-3 px-8 py-3.5 rounded-[1.5rem] text-[11px] font-black uppercase tracking-[0.2em] transition-all duration-500 ${
              activeHub === hub.id 
                ? 'bg-blue-600 text-white shadow-[0_0_30px_rgba(37,99,235,0.4)]' 
                : 'text-slate-500 hover:text-white hover:bg-white/5'
            }`}
          >
            {hub.icon} {hub.label}
          </button>
        ))}
      </div>

      {/* Unified Bento Matrix (Intelligence Orchestration) */}
      <div className="relative z-10">
        
        {activeHub === 'ops' && (
          <div className="grid grid-cols-12 gap-8 animate-in slide-in-from-bottom-12 duration-1000">
            
            {/* Level 1: Primary Intelligence Trend */}
            <div className="col-span-12 h-[400px]">
              <SentimentTrend />
            </div>
            
            {/* Level 2: Real-time Instrumentation (12-col synchronization) */}
            <div className="col-span-12 lg:col-span-4 h-[420px]">
              <ASRStreamingTile currentTranscript={currentTranscript} isListening={isListening} />
            </div>
            <div className="col-span-12 lg:col-span-4 h-[420px]">
              <BargeInMonitor interruptionCount={interruptionCount} lastInterruptionTime={interruptionCount > 0 ? "2026-10-27 14:32:01 UTC" : null} />
            </div>
            <div className="col-span-12 lg:col-span-4 h-[420px]">
              <SystemHealthGauge />
            </div>

            {/* Level 3: Forensic Ledger */}
            <div className="col-span-12">
              <ActionLedger />
            </div>

            {/* Platform Telemetry Footer */}
            <div className="col-span-12 flex items-center justify-center pt-10 opacity-10">
               <div className="text-[10px] font-black uppercase tracking-[0.8em] text-slate-500">Institutional Governance & Neural Orchestration Console v4.4.2</div>
            </div>
          </div>
        )}

        {activeHub === 'bots' && (
          <div className="animate-in slide-in-from-bottom-6 duration-700">
            <BotFleetCommand 
              bots={bots} 
              onCreate={() => router.push('/assistant')}
              onDelete={(id) => console.log('Delete bot', id)}
              onSelect={(id) => router.push(`/assistant?bot_id=${id}`)}
            />
          </div>
        )}

        {activeHub === 'accuracy' && (
          <div className="animate-in slide-in-from-bottom-6 duration-700">
            <AccuracyMatrix metrics={tenantMetrics} />
          </div>
        )}

        {activeHub === 'audit' && (
          <div className="space-y-10 animate-in slide-in-from-bottom-6 duration-700">
            <ComplianceHub />
            
            <div className="grid grid-cols-12 gap-8">
              <div className="col-span-12 lg:col-span-4">
                <div className="glass-card rounded-[2.5rem] p-8 h-full bg-blue-500/5 border-blue-500/20">
                   <h4 className="text-sm font-black text-white uppercase tracking-widest mb-4">Node Sovereignty</h4>
                   <p className="text-xs text-slate-500 leading-relaxed font-bold">
                     Direct hardware access and VRAM partitioning is active for this tenant. 
                     All encryption keys are locally sharded.
                   </p>
                </div>
              </div>
              
              {/* V2 Institutional Provenance Link */}
              <div 
                onClick={() => router.push('/audit/provenance')}
                className="col-span-12 lg:col-span-4 group cursor-pointer"
              >
                <div className="glass-card rounded-[2.5rem] p-8 h-full bg-emerald-500/5 border-emerald-500/20 hover:border-emerald-500/50 transition-all duration-500 relative overflow-hidden">
                   <div className="absolute top-[-20%] right-[-10%] w-32 h-32 bg-emerald-500/10 rounded-full blur-[40px] group-hover:scale-150 transition-transform duration-700"></div>
                   <div className="flex items-center justify-between mb-4">
                     <h4 className="text-sm font-black text-white uppercase tracking-widest">Visual Provenance</h4>
                     <ChevronRight size={18} className="text-emerald-500 group-hover:translate-x-1 transition-transform" />
                   </div>
                   <p className="text-xs text-slate-500 leading-relaxed font-bold">
                     Audit the cryptographic evidence chain for every institutional response.
                     Validate statutory fidelity in real-time.
                   </p>
                </div>
              </div>

              <div className="col-span-12 lg:col-span-4">
                 <PIIPurgeUtility />
              </div>
            </div>
          </div>
        )}

      </div>

    </div>
  );
}
