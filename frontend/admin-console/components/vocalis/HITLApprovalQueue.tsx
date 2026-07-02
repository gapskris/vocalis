'use client';
import React, { useState, useEffect } from 'react';
import { Shield, CheckCircle, XCircle, Clock, ExternalLink, AlertTriangle } from 'lucide-react';
import { fetchWithAuth } from '@/lib/api';

interface ApprovalRequest {
  id: number;
  bot_id: number;
  conversation_id: number;
  tool_name: string;
  tool_input: any;
  created_at: string;
}

export default function HITLApprovalQueue() {
  const [approvals, setApprovals] = useState<ApprovalRequest[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchApprovals();
    const interval = setInterval(fetchApprovals, 10000); // Polling for live queue
    return () => clearInterval(interval);
  }, []);

  const fetchApprovals = async () => {
    try {
      const resp = await fetchWithAuth('/api/proxy/api/approvals/pending');
      if (resp.ok) {
        setApprovals(await resp.json());
      }
    } catch (err) {
      console.error("Failed to fetch approvals:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleResolve = async (id: number, action: 'approve' | 'reject') => {
    try {
      const resp = await fetchWithAuth(`/api/proxy/api/approvals/${id}/resolve?action=${action}`, {
        method: 'POST'
      });
      if (resp.ok) {
        setApprovals(prev => prev.filter(a => a.id !== id));
      }
    } catch (err) {
      console.error(`Failed to ${action} approval:`, err);
    }
  };

  if (loading && approvals.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center p-12 bg-white/5 border border-dashed border-white/10 rounded-3xl animate-pulse">
        <Shield size={40} className="text-slate-700 mb-4" />
        <p className="text-[10px] font-black uppercase tracking-widest text-slate-500">Synchronizing Governance Ledger...</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-orange-500/10 flex items-center justify-center text-orange-400">
            <Shield size={20} />
          </div>
          <div>
            <h4 className="text-lg font-black text-white tracking-tighter uppercase">Approval Queue</h4>
            <p className="text-[10px] font-black text-slate-500 uppercase tracking-widest">{approvals.length} Requests Pending</p>
          </div>
        </div>
      </div>

      {approvals.length === 0 ? (
        <div className="p-8 bg-white/5 rounded-3xl border border-white/5 flex flex-col items-center justify-center text-center">
          <CheckCircle size={32} className="text-emerald-500/20 mb-3" />
          <p className="text-xs font-bold text-slate-400 uppercase tracking-tight">Governance Status: Primary Node Synchronized</p>
          <p className="text-[10px] font-black text-slate-600 uppercase tracking-widest mt-1">No interventions required</p>
        </div>
      ) : (
        <div className="space-y-3">
          {approvals.map((req) => (
            <div key={req.id} className="glass-obsidian rounded-2xl p-4 border border-white/5 hover:border-orange-500/30 transition-all group">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="bg-white/5 p-2 rounded-lg text-orange-400 group-hover:bg-orange-500/10 transition-colors">
                     <AlertTriangle size={16} />
                  </div>
                  <div>
                    <span className="text-[10px] font-black text-slate-500 uppercase tracking-[0.2em] block">Resource Authorization</span>
                    <span className="text-sm font-black text-white uppercase tracking-tighter italic">{req.tool_name}</span>
                  </div>
                </div>
                <div className="text-[10px] font-mono text-slate-500 bg-white/5 px-2 py-1 rounded">
                   ID: {req.conversation_id}
                </div>
              </div>

              <div className="bg-black/40 rounded-xl p-3 mb-4 font-mono text-[10px] text-emerald-400/80 border border-white/5 max-h-24 overflow-y-auto">
                <pre>{JSON.stringify(req.tool_input, null, 2)}</pre>
              </div>

              <div className="flex items-center gap-2">
                <button 
                  onClick={() => handleResolve(req.id, 'approve')}
                  className="flex-1 py-2 rounded-xl bg-emerald-500/10 hover:bg-emerald-500 text-emerald-500 hover:text-white transition-all text-[10px] font-black uppercase tracking-widest border border-emerald-500/20 flex items-center justify-center gap-2"
                >
                  <CheckCircle size={14} /> Grant Access
                </button>
                <button 
                  onClick={() => handleResolve(req.id, 'reject')}
                  className="px-4 py-2 rounded-xl bg-red-500/10 hover:bg-red-500 text-red-500 hover:text-white transition-all text-[10px] font-black uppercase tracking-widest border border-red-500/20 flex items-center justify-center"
                >
                  <XCircle size={14} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
