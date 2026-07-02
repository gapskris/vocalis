'use client';
import { useState } from 'react';
import { 
  ChevronDown, 
  ChevronRight, 
  LayoutDashboard, 
  Bot, 
  Database, 
  Activity, 
  ShieldCheck, 
  History,
  Info,
  Plug
} from 'lucide-react';
import { useRouter, usePathname } from 'next/navigation';

export default function Sidebar() {
  const router = useRouter();
  const pathname = usePathname();
  const [buildOpen, setBuildOpen] = useState(true);
  const [intelOpen, setIntelOpen] = useState(true);

  const isActive = (path: string) => pathname === path;

  return (
    <div className="h-screen w-72 glass-obsidian flex flex-col p-6 z-50 border-r border-white/5">
      <div className="flex items-center gap-3 mb-10 px-2 text-white">
        <div className="w-8 h-8 rounded-lg bg-blue-600 glow-cobalt flex items-center justify-center font-bold">V</div>
        <h1 className="text-2xl font-bold tracking-tight">Vocalis</h1>
      </div>
      
      <nav className="flex-1 space-y-6 overflow-y-auto">
        <div className="space-y-1">
          <p className="text-[10px] uppercase tracking-widest text-gray-500 font-bold mb-2 px-3">Overview</p>
          <button 
            onClick={() => router.push('/')}
            className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-200 ${
              isActive('/') ? 'bg-blue-600/10 text-blue-400 border border-blue-500/20' : 'text-gray-300 hover:bg-white/5 hover:text-white'
            }`}
          >
            <LayoutDashboard size={18} />
            <span className="text-sm font-medium">Dashboard</span>
          </button>
        </div>

        <div className="space-y-1">
          <p className="text-[10px] uppercase tracking-widest text-gray-500 font-bold mb-2 px-3">Agentic Core</p>
          <div>
            <button onClick={() => setBuildOpen(!buildOpen)} className="w-full flex items-center justify-between px-3 py-2.5 rounded-xl transition-all duration-200 hover:bg-white/5 text-gray-300 hover:text-white group text-left">
              <div className="flex items-center gap-3">
                <Bot size={18} />
                <span className="text-sm font-medium">Build</span>
              </div>
              {buildOpen ? <ChevronDown size={14} className="text-gray-500" /> : <ChevronRight size={14} className="text-gray-500" />}
            </button>
            {buildOpen && (
              <div className="ml-4 mt-2 space-y-1 border-l border-white/5 pl-4">
                <button onClick={() => router.push('/assistants')} className="w-full block px-3 py-2 rounded-lg text-sm text-gray-400 hover:text-white hover:bg-white/5 transition-all text-left">AI Assistants</button>
                <button onClick={() => router.push('/integrations')} className="w-full block px-3 py-2 rounded-lg text-sm text-gray-400 hover:text-white hover:bg-white/5 transition-all text-left">Knowledge Grid</button>
                <button onClick={() => router.push('/integrations')} className="w-full block px-3 py-2 rounded-lg text-sm text-gray-400 hover:text-white hover:bg-white/5 transition-all text-left">Execution Tools</button>
              </div>
            )}
          </div>
        </div>

        <div className="space-y-1">
          <p className="text-[10px] uppercase tracking-widest text-gray-500 font-bold mb-2 px-3">Intelligence</p>
          <div>
            <button onClick={() => setIntelOpen(!intelOpen)} className="w-full flex items-center justify-between px-3 py-2.5 rounded-xl transition-all duration-200 hover:bg-white/5 text-gray-300 hover:text-white group text-left">
              <div className="flex items-center gap-3">
                <Activity size={18} />
                <span className="text-sm font-medium">Governance</span>
              </div>
              {intelOpen ? <ChevronDown size={14} className="text-gray-500" /> : <ChevronRight size={14} className="text-gray-500" />}
            </button>
            {intelOpen && (
              <div className="ml-4 mt-2 space-y-1 border-l border-white/5 pl-4">
                <button onClick={() => router.push('/superadmin/compliance')} className="w-full block px-3 py-2 rounded-lg text-sm text-gray-400 hover:text-white hover:bg-white/5 transition-all text-left flex items-center gap-2">
                  <ShieldCheck size={12} className="text-blue-500" /> Compliance
                </button>
                <button onClick={() => router.push('/audit')} className="w-full block px-3 py-2 rounded-lg text-sm text-gray-400 hover:text-white hover:bg-white/5 transition-all text-left">Audit Ledger</button>
              </div>
            )}
          </div>
        </div>
      </nav>

      <div className="mt-auto pt-6 border-t border-white/5">
        <a href="#" className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-gray-400 hover:text-white transition-colors">
          <Info size={16} />
          Institutional Support
        </a>
      </div>
    </div>
  );
}
