'use client';
import React, { useState, useEffect } from 'react';
import { Check, X, Shield, Clock, Info, MessageSquare, Bot as BotIcon } from 'lucide-react';
import { useDesignSystem } from '../app/context/DesignSystemContext';

interface ApprovalRequest {
  id: number;
  bot_id: number;
  conversation_id: number;
  tool_name: string;
  tool_input: any;
  created_at: string;
}

export default function ApprovalInbox() {
  const [approvals, setApprovals] = useState<ApprovalRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState<number | null>(null);
  const { theme, designMode } = useDesignSystem();

  useEffect(() => {
    fetchApprovals();
    const interval = setInterval(fetchApprovals, 10000); // Poll every 10s
    return () => clearInterval(interval);
  }, []);

  const fetchApprovals = async () => {
    try {
      const resp = await fetch('/api/approvals/pending');
      if (resp.ok) {
        const data = await resp.json();
        setApprovals(data);
      }
    } catch (err) {
      console.error("Failed to fetch approvals:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleResolve = async (id: number, action: 'approve' | 'reject') => {
    setProcessing(id);
    try {
      const resp = await fetch(`/api/approvals/${id}/resolve?action=${action}`, {
        method: 'POST'
      });
      if (resp.ok) {
        setApprovals(prev => prev.filter(a => a.id !== id));
      }
    } catch (err) {
      console.error(`Failed to ${action} approval:`, err);
    } finally {
      setProcessing(null);
    }
  };

  if (loading && approvals.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center p-12 space-y-4 animate-pulse">
        <div className="w-12 h-12 rounded-full bg-blue-500/20 flex items-center justify-center">
          <Shield className="text-blue-500 animate-bounce" size={24} />
        </div>
        <p className="text-sm font-medium text-slate-500 uppercase tracking-widest">Scanning Authorization Queue...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h2 className={`text-2xl font-black tracking-tight ${theme === 'dark' ? 'text-white' : 'text-slate-900'}`}>
            Security Control Center
          </h2>
          <p className="text-sm text-slate-500 font-medium">
            Review and authorize sensitive agent actions in real-time.
          </p>
        </div>
        <div className={`px-4 py-1.5 rounded-full text-xs font-bold uppercase tracking-widest border ${theme === 'dark' ? 'bg-blue-500/10 border-blue-500/20 text-blue-400' : 'bg-blue-50 border-blue-100 text-blue-600'}`}>
          {approvals.length} Pending Actions
        </div>
      </div>

      {approvals.length === 0 ? (
        <div className={`rounded-2xl border p-12 text-center space-y-4 ${theme === 'dark' ? 'bg-slate-900/40 border-white/5' : 'bg-slate-50 border-slate-200'}`}>
          <div className="w-16 h-16 rounded-full bg-emerald-500/10 flex items-center justify-center mx-auto">
            <Check className="text-emerald-500" size={32} />
          </div>
          <div>
            <h3 className={`text-lg font-bold ${theme === 'dark' ? 'text-white' : 'text-slate-900'}`}>All Clear</h3>
            <p className="text-sm text-slate-500 max-w-xs mx-auto mt-1">
              There are no actions currently awaiting manual authorization. Your agents are operating within established safety parameters.
            </p>
          </div>
        </div>
      ) : (
        <div className="grid gap-4">
          {approvals.map((approval) => (
            <div 
              key={approval.id} 
              className={`group relative overflow-hidden rounded-2xl border transition-all duration-300 hover:shadow-2xl hover:scale-[1.01] ${
                theme === 'dark' 
                  ? 'bg-slate-900/60 border-white/10 hover:border-blue-500/50' 
                  : 'bg-white border-slate-200 hover:border-blue-300'
              }`}
            >
              <div className="p-6 flex flex-col md:flex-row md:items-center gap-6">
                {/* Left: Bot/Conv Info */}
                <div className="flex items-start gap-4 flex-1">
                  <div className={`w-12 h-12 rounded-xl flex items-center justify-center border shadow-lg ${
                    theme === 'dark' ? 'bg-slate-800 border-white/5' : 'bg-blue-50 border-blue-100'
                  }`}>
                    <BotIcon className={theme === 'dark' ? 'text-blue-400' : 'text-blue-600'} size={24} />
                  </div>
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className={`text-[10px] font-black uppercase tracking-[0.2em] px-2 py-0.5 rounded bg-slate-500/10 text-slate-500`}>
                        Action Required
                      </span>
                      <span className="flex items-center gap-1 text-[10px] font-bold text-slate-500">
                        <Clock size={10} /> {new Date(approval.created_at).toLocaleTimeString()}
                      </span>
                    </div>
                    <h4 className={`text-lg font-bold leading-tight ${theme === 'dark' ? 'text-white' : 'text-slate-900'}`}>
                      Authorize <span className="text-blue-500">"{approval.tool_name}"</span>
                    </h4>
                    <div className="flex items-center gap-3 text-xs text-slate-500 font-medium mt-1">
                      <span className="flex items-center gap-1"><BotIcon size={14} /> Bot ID: {approval.bot_id}</span>
                      <span className="flex items-center gap-1"><MessageSquare size={14} /> Conv: #{approval.conversation_id}</span>
                    </div>
                  </div>
                </div>

                {/* Center: Tool Input Snippet */}
                <div className={`flex-[1.5] p-3 rounded-xl border font-mono text-xs overflow-hidden max-h-24 relative ${
                  theme === 'dark' ? 'bg-black/40 border-white/5 text-slate-400' : 'bg-slate-50 border-slate-200 text-slate-600'
                }`}>
                  <div className="label-text mb-2 text-blue-500/80">Proposed Tool Payload</div>
                  {JSON.stringify(approval.tool_input, null, 2)}
                  <div className={`absolute inset-x-0 bottom-0 h-8 bg-gradient-to-t ${theme === 'dark' ? 'from-slate-900' : 'from-slate-50'}`} />
                </div>

                {/* Right: Actions */}
                <div className="flex items-center gap-3">
                  <button
                    disabled={processing !== null}
                    onClick={() => handleResolve(approval.id, 'reject')}
                    className={`flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl font-bold text-sm transition-all border
                      ${theme === 'dark' 
                        ? 'border-red-500/20 text-red-400 hover:bg-red-500/10' 
                        : 'border-red-200 text-red-600 hover:bg-red-50'}`}
                  >
                    <X size={18} /> Reject
                  </button>
                  <button
                    disabled={processing !== null}
                    onClick={() => handleResolve(approval.id, 'approve')}
                    className={`flex items-center justify-center gap-2 px-6 py-2.5 rounded-xl font-bold text-sm transition-all shadow-lg active:scale-95
                      ${theme === 'dark'
                        ? 'bg-blue-600 text-white hover:bg-blue-500 shadow-blue-500/20'
                        : 'bg-blue-600 text-white hover:bg-blue-700 shadow-blue-200'}`}
                  >
                    {processing === approval.id ? (
                      <div className="w-4 h-4 border-2 border-white/20 border-t-white rounded-full animate-spin" />
                    ) : (
                      <>
                        <Shield size={18} className="animate-pulse" />
                        Authorize
                      </>
                    )}
                  </button>
                </div>
              </div>

              {/* Security Banner Decoration */}
              <div className="absolute top-0 right-0 p-1">
                <div className="w-20 h-20 bg-blue-500/5 rounded-full -mr-10 -mt-10 blur-2xl" />
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Security Context Footer */}
      <div className={`p-4 rounded-xl flex items-start gap-3 border ${
        theme === 'dark' ? 'bg-blue-500/5 border-blue-500/10' : 'bg-blue-50/50 border-blue-100'
      }`}>
        <Info className="text-blue-500 shrink-0" size={18} />
        <p className="text-[11px] leading-relaxed text-slate-500">
          <strong>Institutional Governance Rule 704:</strong> Actions requiring authorization have been identified as high-risk by the Agentic LLM Router. Authors are responsible for ensuring all security context is valid before providing explicit authorization. Rejections are logged and the agent will inform the user that the request was denied by an administrator.
        </p>
      </div>
    </div>
  );
}
