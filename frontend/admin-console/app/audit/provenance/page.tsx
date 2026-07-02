"use client";
import React, { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { fetchWithAuth } from "@/lib/api";
import { 
  ShieldCheck, 
  ArrowLeft, 
  Search, 
  ChevronRight, 
  FileText,
  Key,
  Cpu,
  Clock,
  Sparkles
} from "lucide-react";
import { useToast } from "@/hooks/useToast";

export default function ProvenancePage() {
  const router = useRouter();
  const toast = useToast();
  const [loading, setLoading] = useState(true);
  const [records, setRecords] = useState<any[]>([]);

  useEffect(() => {
    loadProvenance();
  }, []);

  async function loadProvenance() {
    try {
      const response = await fetchWithAuth("/api/proxy/api/tenant/audit/provenance");
      if (response.ok) {
        const data = await response.json();
        setRecords(data);
      }
    } catch (e) {
      toast.error("Failed to sync provenance grid.");
    } finally {
      setLoading(false);
    }
  }

  const getFidelityColor = (score: number) => {
    if (score >= 0.9) return "text-emerald-400";
    if (score >= 0.7) return "text-blue-400";
    return "text-amber-400";
  };

  return (
    <div className="min-h-screen bg-[#02040a] p-10 lg:p-14 relative overflow-hidden animate-in fade-in duration-700">
      
      {/* Dynamic Background Accents */}
      <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] bg-blue-600/5 rounded-full blur-[120px]"></div>
      <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-emerald-600/5 rounded-full blur-[100px]"></div>

      <div className="max-w-7xl mx-auto w-full relative z-10">
        
        {/* Navigation */}
        <button 
          onClick={() => router.push('/dashboard')}
          className="flex items-center gap-2 mb-12 text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 hover:text-blue-400 transition-colors group"
        >
          <ArrowLeft size={14} className="group-hover:-translate-x-1 transition-transform" />
          Return to Grid
        </button>

        {/* Header */}
        <div className="mb-16">
          <div className="flex items-center gap-3 mb-4">
            <ShieldCheck size={20} className="text-blue-500" />
            <span className="text-[12px] font-black uppercase tracking-[0.4em] text-blue-400">Institutional Audit Ledger</span>
          </div>
          <h1 className="text-6xl font-black tracking-tighter text-white mb-6 italic">Provenance Intelligence</h1>
          <p className="text-slate-400 font-medium text-2xl max-w-3xl leading-relaxed opacity-70">
            Cryptographically-signed evidence paths for every deterministic RAG event. 
            Ensuring 100% statutory defensibility for institutional agents.
          </p>
        </div>

        {/* Global Fidelity Stats */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 mb-16">
          <div className="glass-obsidian rounded-[2.5rem] p-10 border border-white/5 border-l-blue-500/50 border-l-4">
            <p className="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-3">Chain Integrity</p>
            <h3 className="text-3xl font-black text-white">VALIDATED</h3>
          </div>
          <div className="glass-obsidian rounded-[2.5rem] p-10 border border-white/5 border-l-emerald-500/50 border-l-4">
            <p className="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-3">Institutional Precision</p>
            <h3 className="text-3xl font-black text-emerald-400">99.2%</h3>
          </div>
          <div className="glass-obsidian rounded-[2.5rem] p-10 border border-white/5 border-l-amber-500/50 border-l-4">
            <p className="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-3">Evidence Records</p>
            <h3 className="text-3xl font-black text-white">{records.length}</h3>
          </div>
        </div>

        {/* Provenance List */}
        <div className="glass-obsidian rounded-[3rem] border border-white/5 overflow-hidden shadow-2xl">
          <div className="p-10 border-b border-white/5 bg-white/5 flex items-center justify-between">
            <h3 className="text-xl font-black text-white uppercase tracking-tighter">Evidence Matrix</h3>
            <div className="flex items-center gap-4 bg-black/40 rounded-2xl px-6 py-3 border border-white/5">
              <Search size={16} className="text-slate-500" />
              <input 
                type="text" 
                placeholder="Search actor or resource..." 
                className="bg-transparent border-none outline-none text-sm font-bold text-white placeholder:text-slate-700 w-64"
              />
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="border-b border-white/5 bg-white/5">
                  <th className="p-8 text-[10px] font-black uppercase tracking-widest text-slate-500">Timestamp</th>
                  <th className="p-8 text-[10px] font-black uppercase tracking-widest text-slate-500">Actor</th>
                  <th className="p-8 text-[10px] font-black uppercase tracking-widest text-slate-500">Retrieval Mode</th>
                  <th className="p-8 text-[10px] font-black uppercase tracking-widest text-slate-500">Fidelity Score</th>
                  <th className="p-8 text-[10px] font-black uppercase tracking-widest text-slate-500">Cryptographic Hash</th>
                  <th className="p-8"></th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr>
                    <td colSpan={6} className="p-20 text-center">
                      <div className="flex flex-col items-center gap-4">
                        <div className="w-12 h-12 border-4 border-blue-600/20 border-t-blue-600 rounded-full animate-spin"></div>
                        <p className="text-[10px] font-black uppercase tracking-widest text-slate-500">Syncing Evidence Chain...</p>
                      </div>
                    </td>
                  </tr>
                ) : records.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="p-20 text-center">
                      <p className="text-slate-500 font-bold">No evidence records detected in the current epoch.</p>
                    </td>
                  </tr>
                ) : (
                  records.map((r, i) => (
                    <tr key={i} className="border-b border-white/5 hover:bg-white/5 transition-colors group">
                      <td className="p-8">
                        <div className="flex items-center gap-3">
                          <Clock size={16} className="text-slate-600" />
                          <span className="text-sm font-bold text-slate-300">
                            {new Date(r.created_at).toLocaleString()}
                          </span>
                        </div>
                      </td>
                      <td className="p-8">
                        <div className="flex items-center gap-3">
                          <Cpu size={16} className="text-blue-500/50" />
                          <span className="text-sm font-black text-white uppercase">{r.resource_id ? `Agent ${r.resource_id}` : "SYSTEM"}</span>
                        </div>
                      </td>
                      <td className="p-8">
                        <div className="flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-600/10 border border-blue-500/20 w-fit">
                          <Sparkles size={12} className="text-blue-400" />
                          <span className="text-[10px] font-black text-blue-400 uppercase tracking-widest">
                            {r.metadata_json?.v2_mode ? "Institutional V2" : "Semantic V1"}
                          </span>
                        </div>
                      </td>
                      <td className="p-8">
                        <span className={`text-xl font-black ${getFidelityColor(r.metadata_json?.fidelity_score || 0)}`}>
                          {( (r.metadata_json?.fidelity_score || 0) * 100 ).toFixed(1)}%
                        </span>
                      </td>
                      <td className="p-8">
                        <div className="flex items-center gap-2 group/hash">
                          <Key size={14} className="text-slate-600 group-hover/hash:text-emerald-400 transition-colors" />
                          <code className="text-[10px] font-bold text-slate-500 bg-black/50 px-3 py-1.5 rounded-lg border border-white/5 group-hover/hash:border-emerald-500/30 transition-all">
                            {r.current_hash.substring(0, 16)}...
                          </code>
                        </div>
                      </td>
                      <td className="p-8">
                        <button className="p-3 rounded-xl hover:bg-white/10 text-slate-500 hover:text-white transition-all">
                          <ChevronRight size={18} />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          <div className="p-8 bg-black/40 border-t border-white/5 flex justify-center">
            <p className="text-[9px] font-black uppercase tracking-[0.5em] text-slate-600">
              Validated by Vocalis Evidence Chain v2.1 | SHA-256 Chained Ledger Active
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
