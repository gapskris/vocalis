'use client';
import React, { useState } from 'react';
import { Trash2, ShieldAlert, CheckCircle, RefreshCcw, Database, Lock } from 'lucide-react';
import { fetchWithAuth } from '@/lib/api';
import { useToast } from '@/hooks/useToast';

export default function PIIPurgeUtility() {
  const [purging, setPurging] = useState(false);
  const toast = useToast();

  const handlePurge = async (tier: string) => {
    if (!confirm(`CRITICAL ACTION: This will permanently scrub all PII from the ${tier} tier. Are you sure?`)) return;
    
    setPurging(true);
    try {
      const tenantId = typeof window !== 'undefined' ? localStorage.getItem('tenant_id') : null;
      // Institutional Route Sync: Mapping to BFF superadmin router
      const endpoint = tier === 'conversations' 
        ? `/api/proxy/api/super-admin/compliance/purge-conversations/${tenantId}`
        : `/api/proxy/api/super-admin/compliance/purge-audit-logs/${tenantId}`;

      const resp = await fetchWithAuth(endpoint, {
        method: 'POST'
      });
      
      if (resp.ok) {
        toast.success(`Compliance synchronization complete: ${tier} purge successful.`);
      } else {
        toast.error(`Purge failed: Access Denied to Institutional Core.`);
      }
    } catch (err) {
      console.error("Purge failure:", err);
    } finally {
      setPurging(false);
    }
  };

  return (
    <div className="glass-card rounded-[2.5rem] p-10 relative overflow-hidden group">
      {/* Background Pulse */}
      <div className="absolute -top-24 -right-24 w-64 h-64 bg-red-600/5 blur-[100px] pointer-events-none group-hover:bg-red-600/10 transition-all duration-1000"></div>

      <div className="flex items-center gap-4 mb-8">
        <div className="w-14 h-14 rounded-2xl bg-red-500/10 flex items-center justify-center text-red-500 shadow-[0_0_30px_rgba(239,68,68,0.1)]">
          <Trash2 size={28} />
        </div>
        <div>
          <h3 className="text-2xl font-black text-white tracking-tighter uppercase">Compliance PII Purge</h3>
          <p className="text-[10px] font-black uppercase tracking-[0.3em] text-slate-500">Institutional Privacy Hub (GDPR-S)</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 relative z-10">
        <div className="bg-black/20 border border-white/5 p-6 rounded-3xl hover:border-red-500/20 transition-all">
          <div className="flex items-center gap-3 mb-4">
            <Database size={18} className="text-red-400" />
            <h4 className="text-sm font-black text-white uppercase tracking-tight">Conversation Scrub</h4>
          </div>
          <p className="text-xs font-bold text-slate-500 mb-6 leading-relaxed">
            Permanently remove all message history and AI traces for the entire tenant. 
            <span className="text-red-500/80 block mt-1 italic">Immutable Action.</span>
          </p>
          <button 
            disabled={purging}
            onClick={() => handlePurge('conversations')}
            className="w-full py-3 bg-red-500/10 hover:bg-red-500 text-red-500 hover:text-white transition-all rounded-xl text-[10px] font-black uppercase tracking-widest flex items-center justify-center gap-2 border border-red-500/20"
          >
            {purging ? <RefreshCcw size={14} className="animate-spin" /> : <Lock size={14} />}
            Initialize Data Purge
          </button>
        </div>

        <div className="bg-black/20 border border-white/5 p-6 rounded-3xl hover:border-red-500/20 transition-all">
          <div className="flex items-center gap-3 mb-4">
            <ShieldAlert size={18} className="text-red-400" />
            <h4 className="text-sm font-black text-white uppercase tracking-tight">Audit Chain Reset</h4>
          </div>
          <p className="text-xs font-bold text-slate-500 mb-6 leading-relaxed">
            Flush non-essential governance logs older than 90 days. 
            <span className="text-emerald-500/80 block mt-1 italic">Maintains Compliance Integrity.</span>
          </p>
          <button 
            disabled={purging}
            onClick={() => handlePurge('audit_logs')}
            className="w-full py-3 bg-red-500/10 hover:bg-red-500 text-red-500 hover:text-white transition-all rounded-xl text-[10px] font-black uppercase tracking-widest flex items-center justify-center gap-2 border border-red-500/20"
          >
            {purging ? <RefreshCcw size={14} className="animate-spin" /> : <Database size={14} />}
            Scrub Old Audit Chains
          </button>
        </div>
      </div>

      <div className="mt-8 flex items-center gap-2 px-1">
        <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></div>
        <p className="text-[10px] font-black text-slate-600 uppercase tracking-[0.2em]">All purge events are recorded in the SHA-256 Governance Ledger.</p>
      </div>
    </div>
  );
}
