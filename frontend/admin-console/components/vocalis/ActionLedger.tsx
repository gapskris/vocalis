import React, { useEffect, useState } from 'react';
import { Terminal, Activity, Cpu, Zap, Database, Search } from 'lucide-react';
import { fetchWithAuth } from '@/lib/api';

interface HexEvent {
  id: string;
  user_id: string;
  type: 'system' | 'api' | 'batch' | 'data';
  timestamp: string;
}

export default function ActionLedger() {
  const [events, setEvents] = useState<HexEvent[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchLogs = async () => {
    try {
      const resp = await fetchWithAuth('/api/proxy/api/tenant/audit-logs?limit=10');
      if (resp.ok) {
        const data = await resp.json();
        
        // Institutional Guard: Ensure data is an array before processing
        if (!data || !Array.isArray(data)) {
          console.warn("[ActionLedger] Invalid audit payload received:", data);
          setEvents([]);
          return;
        }

        // Map backend audit logs to UI HexEvent format
        const mapped = data.map((log: any) => {
          const action = log.action || '';
          return {
            id: String(log.id).padStart(4, '0').toUpperCase(),
            user_id: log.user_email || log.user_id || 'SYSTEM',
            type: action.includes('API') || action.includes('FETCH') ? 'api' : 
                  action.includes('DATA') || action.includes('CONNECT') ? 'data' : 'system',
            timestamp: log.created_at 
              ? new Date(log.created_at).toISOString().replace('T', ' ').substring(0, 19) + ' UTC'
              : 'CHRONOS_UNKNOWN'
          };
        });
        setEvents(mapped);
      }
    } catch (err) {
      console.error("ActionLedger fetch failed", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
    const interval = setInterval(fetchLogs, 20000); // 20s refresh
    return () => clearInterval(interval);
  }, []);

  const getTypeColor = (type: HexEvent['type']) => {
    switch (type) {
      case 'system': return 'text-emerald-400 group-hover:text-glow-emerald';
      case 'api': return 'text-blue-400 group-hover:text-blue-300';
      case 'batch': return 'text-purple-400 group-hover:text-glow-purple';
      case 'data': return 'text-slate-400 group-hover:text-slate-200';
      default: return 'text-slate-400';
    }
  };

  const getTypeLabel = (type: HexEvent['type']) => {
    switch (type) {
      case 'system': return 'System Event';
      case 'api': return 'API Call';
      case 'batch': return 'Batch Process';
      case 'data': return 'Data Import';
    }
  };

  return (
    <div className="flex flex-col h-full glass-card p-10 relative overflow-hidden group">
      {/* Decorative Glow */}
      <div className="absolute bottom-0 right-0 w-32 h-32 bg-emerald-500/5 blur-[80px] pointer-events-none"></div>

      <div className="flex items-center justify-between mb-10 relative z-10">
        <div className="flex items-center gap-4">
          <Terminal size={20} className="text-emerald-500" />
          <h3 className="text-[10px] font-black uppercase tracking-[0.4em] text-slate-500">Action Ledger</h3>
        </div>
        <div className="flex items-center gap-2">
           <div className="w-1.5 h-1.5 rounded-full bg-emerald-500/20"></div>
           <div className="w-1.5 h-1.5 rounded-full bg-emerald-500/40 animate-pulse"></div>
        </div>
      </div>

      <div className="flex-1 space-y-8 overflow-y-auto no-scrollbar relative z-10 pr-2">
        {events.map((event, idx) => (
          <div 
            key={event.id + idx} 
            className="group flex flex-col gap-2 animate-in slide-in-from-right-8 duration-1000"
          >
            <div className="flex items-center gap-3">
              <span className={`text-[12px] font-black tracking-[0.1em] transition-all duration-500 ${getTypeColor(event.type)}`}>
                [#{event.id}]
              </span>
              <span className="text-[10px] font-black text-slate-500 uppercase tracking-widest opacity-60">
                (User: {event.user_id})
              </span>
            </div>
            
            <div className="flex items-center justify-between text-[10px] font-black uppercase tracking-widest text-slate-500">
               <span className="flex items-center gap-3">
                  <div className={`w-1.5 h-1.5 rounded-full ${getTypeColor(event.type).split(' ')[0].replace('text', 'bg')} shadow-[0_0_8px_currentColor]`}></div>
                  {getTypeLabel(event.type)}
               </span>
               <span className="text-slate-700">{event.timestamp}</span>
            </div>
            
            <div className="w-full h-px bg-gradient-to-r from-white/[0.03] to-transparent mt-3 group-last:hidden"></div>
          </div>
        ))}
      </div>

      <div className="mt-10 pt-8 border-t border-white/5 flex items-center justify-between relative z-10">
         <div className="flex flex-col">
            <span className="text-[10px] font-black text-slate-700 uppercase tracking-[0.3em] mb-1">Institutional Ledger</span>
            <span className="text-[8px] font-black text-slate-800 uppercase tracking-widest italic">Vocalis Core v4.4.2</span>
         </div>
         <div className="flex items-center gap-4 bg-white/[0.02] border border-white/5 px-4 py-2 rounded-2xl">
            <Activity size={14} className="text-emerald-500/50" />
            <span className="text-xs font-black text-white tracking-widest">LIVE</span>
         </div>
      </div>
    </div>
  );
}
