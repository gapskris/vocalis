'use client';
import { useState, useEffect } from 'react';
import { 
  ChevronDown, 
  ChevronRight, 
  LayoutDashboard, 
  Bot, 
  History, 
  ShieldCheck, 
  Hammer, 
  Database, 
  Box, 
  Key, 
  Plug, 
  Users, 
  CreditCard, 
  HelpCircle,
  Sparkles,
  Lock,
  Globe,
  Cpu,
  LayoutGrid,
  Activity
} from 'lucide-react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useAuth } from '../app/context/AuthContext';
import { useDesignSystem } from '../app/context/DesignSystemContext';
import { InstitutionalSeal } from './vocalis/Branding';

export default function Sidebar({ isOpen, setIsOpen }: { isOpen?: boolean, setIsOpen?: (val: boolean) => void }) {
  const pathname = usePathname();
  const [buildOpen, setBuildOpen] = useState(true);
  const [pendingApprovals, setPendingApprovals] = useState(0);
  const { user } = useAuth();
  
  useEffect(() => {
    if (user?.role === 'admin' || user?.role === 'super_admin' || user?.role === 'owner') {
      const fetchCount = async () => {
        try {
          const resp = await fetch('/api/proxy/api/approvals/pending');
          if (resp.ok) {
            const data = await resp.json();
            setPendingApprovals(data.length);
          }
        } catch {}
      };
      fetchCount();
      const interval = setInterval(fetchCount, 30000);
      return () => clearInterval(interval);
    }
  }, [user]);

  const isAdminOrSuper = user?.role === 'admin' || user?.role === 'super_admin' || user?.role === 'owner';
  const isSuper = user?.role === 'super_admin';

  const linkBase = "flex items-center gap-3 px-4 py-3 rounded-[1.25rem] transition-all duration-500 group relative overflow-hidden";
  const linkActive = `bg-blue-600/10 text-blue-400 border border-blue-500/20 shadow-[0_0_20px_rgba(59,130,246,0.1)]`;
  const linkInactive = `text-slate-400 hover:bg-white/5 hover:text-white border border-transparent hover:border-white/5`;

  const getClassName = (href: string) => {
    return `${linkBase} ${pathname === href ? linkActive : linkInactive}`;
  };

  return (
    <>
      {isOpen && (
        <div 
          className="fixed inset-0 bg-black/80 z-40 md:hidden backdrop-blur-xl transition-opacity"
          onClick={() => setIsOpen?.(false)}
        />
      )}
      <div className={`fixed md:relative z-50 h-screen w-80 flex flex-col transition-all duration-500 ${isOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'} glass-obsidian border-r border-white/5 p-8`}>
        
        {/* Institutional Branding */}
        <div className="mb-12">
          <InstitutionalSeal />
        </div>
        
        <nav className="flex-1 space-y-10 overflow-y-auto pr-2 custom-scrollbar">
          
          {/* Dashboard Cluster */}
          <div className="space-y-3">
            <p className="px-4 text-[10px] font-black uppercase tracking-[0.4em] mb-4 text-slate-600">Nexus Hub</p>
            <Link href="/dashboard" className={getClassName('/dashboard')}>
              <LayoutDashboard size={18} />
              <span className="text-xs font-black uppercase tracking-widest">Nexus Overview</span>
            </Link>
            <Link href="/assistant" className={getClassName('/assistant')}>
              <Cpu size={18} />
              <span className="text-xs font-black uppercase tracking-widest">Persona Terminal</span>
            </Link>
            <Link href="/conversations" className={getClassName('/conversations')}>
              <History size={18} />
              <span className="text-xs font-black uppercase tracking-widest">Secure Archive</span>
            </Link>
          </div>

          {/* Intelligence Modules */}
          {isAdminOrSuper && (
            <div className="space-y-3">
              <p className="px-4 text-[10px] font-black uppercase tracking-[0.4em] mb-4 text-slate-600">Intelligence</p>
              <Link href="/approvals" className={`${getClassName('/approvals')} relative`}>
                <ShieldCheck size={18} />
                <span className="text-xs font-black uppercase tracking-widest">Audit Ledger</span>
                {pendingApprovals > 0 && (
                  <span className="absolute right-4 w-5 h-5 rounded-full bg-red-500 text-[9px] font-black text-white flex items-center justify-center animate-pulse shadow-lg shadow-red-500/40 border border-red-400/20">
                    {pendingApprovals}
                  </span>
                )}
              </Link>
              
              <div>
                <button 
                  onClick={() => setBuildOpen(!buildOpen)} 
                  className={`w-full ${linkBase} ${linkInactive} justify-between`}
                >
                  <div className="flex items-center gap-3">
                    <Hammer size={18} />
                    <span className="text-xs font-black uppercase tracking-widest">Agentic Build</span>
                  </div>
                  {buildOpen ? <ChevronDown size={14} className="opacity-40" /> : <ChevronRight size={14} className="opacity-40" />}
                </button>
                {buildOpen && (
                  <div className="ml-7 mt-3 space-y-1 border-l border-white/5 pl-5 animate-in slide-in-from-top-4 duration-500">
                    <Link href="/data-sources" className={`block py-2.5 text-[10px] font-black uppercase tracking-widest transition-all ${pathname === '/data-sources' ? 'text-blue-400' : 'text-slate-500 hover:text-blue-400'}`}>Semantic Vault</Link>
                    <Link href="/api-keys" className={`block py-2.5 text-[10px] font-black uppercase tracking-widest transition-all ${pathname === '/api-keys' ? 'text-blue-400' : 'text-slate-500 hover:text-blue-400'}`}>Credential Vault</Link>
                    <Link href="/integrations" className={`block py-2.5 text-[10px] font-black uppercase tracking-widest transition-all ${pathname === '/integrations' ? 'text-blue-400' : 'text-slate-500 hover:text-blue-400'}`}>Connectivity Grid</Link>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Control Center */}
          {isAdminOrSuper && (
            <div className="space-y-3">
              <p className="px-4 text-[10px] font-black uppercase tracking-[0.4em] mb-4 text-slate-600">Governance</p>
              <Link href="/workspace" className={getClassName('/workspace')}>
                <Users size={18} />
                <span className="text-xs font-black uppercase tracking-widest">Global Governance</span>
              </Link>
              {isSuper && (
                <Link href="/super-admin" className={`${getClassName('/super-admin')} border-red-500/10`}>
                  <Lock size={18} className="text-red-500" />
                  <span className={`text-xs font-black uppercase tracking-widest ${pathname === '/super-admin' ? 'text-red-400' : 'text-red-500/80'}`}>Command Center</span>
                </Link>
              )}
            </div>
          )}
        </nav>

        {/* Global Status Footer */}
        <div className="mt-auto pt-8 border-t border-white/5 space-y-4">
          <div className="px-4 py-4 rounded-2xl bg-white/[0.02] border border-white/5 flex items-center justify-between">
             <div className="flex items-center gap-3">
                <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></div>
                <span className="text-[10px] font-black uppercase tracking-widest text-slate-500">Grid Status</span>
             </div>
             <span className="text-[10px] font-black uppercase text-emerald-400">99.9%</span>
          </div>
          
          <div className="flex items-center justify-between px-2">
             <div className="flex items-center gap-4">
                <HelpCircle size={16} className="text-slate-600 hover:text-white cursor-pointer transition-colors" />
                <Settings size={16} className="text-slate-600 hover:text-white cursor-pointer transition-colors" />
             </div>
             <div className="w-8 h-8 rounded-xl bg-blue-600/10 border border-blue-500/20 flex items-center justify-center text-blue-400 font-black text-xs uppercase cursor-pointer hover:bg-blue-600/20 transition-all">
                {user?.name?.charAt(0) || 'V'}
             </div>
          </div>
        </div>
      </div>
    </>
  );
}

function Settings(props: any) {
  return (
    <svg {...props} width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.1a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>
    </svg>
  );
}
