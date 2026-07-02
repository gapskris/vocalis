'use client';
import { Shield, Search, User, Calendar, Activity, Lock, Eye } from 'lucide-react';
import { useEffect, useState } from 'react';
import { format } from 'date-fns';
import { fetchWithAuth } from '@/lib/api';

interface AuditLog {
  id: number;
  action: string;
  resource_type: string;
  resource_id: string | null;
  audit_metadata: any;
  created_at: string;
}

import HITLPerformanceGrid from '../HITLPerformanceGrid';
import HITLApprovalQueue from './HITLApprovalQueue';
import PIIPurgeUtility from './PIIPurgeUtility';

export default function ComplianceHub() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    const fetchLogs = async () => {
      try {
        const resp = await fetchWithAuth('/api/proxy/api/tenant/audit-logs');
        if (resp.ok) {
          const data = await resp.json();
          setLogs(Array.isArray(data) ? data : []);
        }
      } catch (err) {
        console.error("Audit fetch failed", err);
      } finally {
        setLoading(false);
      }
    };
    fetchLogs();
  }, []);

  const filteredLogs = logs.filter(log => 
    log.action.toLowerCase().includes(searchTerm.toLowerCase()) ||
    log.resource_type.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="space-y-8 animate-in slide-in-from-bottom-4 duration-500">
      
      {/* Level 1: Institutional Security Stats */}
      <HITLPerformanceGrid />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Level 2: Real-time Orchestration Queue (4 columns) */}
        <div className="lg:col-span-4 glass-card rounded-[2.5rem] p-8">
          <HITLApprovalQueue />
        </div>

        {/* Level 2: Immutable Governance Ledger (8 columns) */}
        <div className="lg:col-span-8 glass-card rounded-[2.5rem] p-10">
      
      {/* Search & Identity */}
      <div className="flex flex-col md:flex-row items-center justify-between gap-6 mb-10">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-2xl bg-red-500/10 flex items-center justify-center text-red-400 shadow-[0_0_20px_rgba(239,68,68,0.1)]">
            <Lock size={24} />
          </div>
          <div>
            <h3 className="text-2xl font-black text-white tracking-tighter uppercase">Compliance Audit Hub</h3>
            <p className="text-[10px] font-black uppercase tracking-[0.2em] text-slate-500">Immutable Governance Ledger</p>
          </div>
        </div>

        <div className="relative w-full md:w-96">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500" size={18} />
          <input 
            type="text"
            placeholder="Filter by Action or Resource..."
            className="w-full pl-12 pr-6 py-3 rounded-2xl border border-white/5 bg-white/5 text-sm font-bold text-white outline-none focus:border-red-500/50 transition-all"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left">
          <thead>
            <tr className="text-[10px] font-black uppercase tracking-[0.2em] text-slate-600 border-b border-white/5">
              <th className="px-6 py-4">Action Event</th>
              <th className="px-6 py-4">Resource Target</th>
              <th className="px-6 py-4">Verification Time</th>
              <th className="px-6 py-4 text-right">Ledger Access</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {loading ? (
              <tr>
                <td colSpan={4} className="px-6 py-12 text-center text-slate-500 italic uppercase text-[10px] font-black tracking-widest animate-pulse">Syncing Chain of Custody...</td>
              </tr>
            ) : filteredLogs.map((log) => (
              <tr key={log.id} className="group hover:bg-red-500/5 transition-colors">
                <td className="px-6 py-6">
                  <span className={`px-3 py-1.5 rounded-lg text-[10px] font-black uppercase tracking-tighter border ${
                    log.action.includes('DELETE') ? 'bg-red-500/10 text-red-400 border-red-500/20' :
                    log.action.includes('CREATE') ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' :
                    'bg-blue-500/10 text-blue-400 border-blue-500/20'
                  }`}>
                    {log.action}
                  </span>
                </td>
                <td className="px-6 py-6 font-bold text-slate-100 uppercase tracking-tight text-sm">
                  {log.resource_type}
                  <span className="block text-[10px] font-mono text-slate-500 mt-0.5">{log.resource_id || 'ID_ROOT'}</span>
                </td>
                <td className="px-6 py-6 text-xs text-slate-400 font-mono">
                  <div className="flex items-center gap-2">
                    <Calendar size={14} className="text-slate-600" />
                    {format(new Date(log.created_at), 'yyyy-MM-dd HH:mm:ss')}
                  </div>
                </td>
                <td className="px-6 py-6 text-right">
                  <button className="text-red-400 hover:text-white flex items-center gap-2 text-[10px] font-black uppercase tracking-widest ml-auto transition-colors">
                    <Eye size={14} /> Inspect Payload
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Level 3: Privacy & Data Sovereignty Controls */}
      <div className="pt-8 border-t border-white/5">
        <div className="flex items-center gap-3 mb-8">
           <div className="w-10 h-10 rounded-xl bg-emerald-600/10 flex items-center justify-center text-emerald-500 border border-emerald-500/20 shadow-lg">
             <Shield size={18} />
           </div>
           <h2 className="text-sm font-black uppercase tracking-[0.3em] text-white">Institutional Privacy Controls</h2>
        </div>
        <PIIPurgeUtility />
      </div>

      </div>
    </div>
  </div>
);
}
