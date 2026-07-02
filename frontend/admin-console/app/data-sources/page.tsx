"use client";
import { useState, useEffect } from 'react';
import { fetchWithAuth } from '@/lib/api';
import { 
  FileText, 
  Link as LinkIcon, 
  Trash2, 
  RefreshCw, 
  Search, 
  ArrowLeft, 
  Database,
  ShieldCheck,
  CloudUpload,
  Globe,
  Sparkles,
  Activity
} from 'lucide-react';
import { useRouter } from 'next/navigation';
import ConfirmModal from '@/components/ConfirmModal';
import KnowledgeConnectors from '@/components/KnowledgeConnectors';
import { useVocalisOps } from '@/hooks/useVocalisOps';

interface DataSource {
  id: number;
  bot_id: number;
  bot_name: string;
  source_type: 'file' | 'url';
  source_name: string;
  status: string;
  error_message?: string;
  uploaded_at: string;
}

export default function DataSourcesPage() {
  const router = useRouter();
  const { bots } = useVocalisOps();
  const [dataSources, setDataSources] = useState<DataSource[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterType, setFilterType] = useState<'all' | 'file' | 'url'>('all');
  const [deleteId, setDeleteId] = useState<number | null>(null);
  
  // Ingestion Modal State
  const [isIngesting, setIsIngesting] = useState(false);
  const [selectedBotId, setSelectedBotId] = useState<number | null>(null);

  useEffect(() => {
    if (bots.length > 0 && !selectedBotId) {
      setSelectedBotId(bots[0].id);
    }
  }, [bots]);

  useEffect(() => {
    fetchDataSources();
  }, []);

  async function fetchDataSources() {
    setLoading(true);
    try {
      const response = await fetchWithAuth('/api/proxy/api/tenant/data-sources');
      if (response.ok) {
        const data = await response.json();
        setDataSources(data);
      }
    } catch (error) {
      console.error('Error fetching data sources:', error);
    } finally {
      setLoading(false);
    }
  }

  async function confirmDelete() {
    if (!deleteId) return;
    const id = deleteId;
    setDeleteId(null);
    try {
      const response = await fetchWithAuth(`/api/proxy/api/data-sources/${id}`, {
        method: 'DELETE'
      });
      if (response.ok) {
        setDataSources(prev => prev.filter(ds => ds.id !== id));
      }
    } catch (error) {
      console.error('Error deleting data source:', error);
    }
  }

  const filteredSources = dataSources.filter(ds => {
    const matchesSearch = ds.source_name.toLowerCase().includes(searchTerm.toLowerCase()) || 
                         ds.bot_name.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesType = filterType === 'all' || ds.source_type === filterType;
    return matchesSearch && matchesType;
  });

  return (
    <div className="min-h-screen bg-[#02040a] p-8 lg:p-12 relative overflow-hidden animate-in fade-in duration-700">
      
      {/* Dynamic Background Accents */}
      <div className="absolute bottom-[-10%] left-[-10%] w-[50%] h-[50%] bg-blue-600/5 rounded-full blur-[120px]"></div>

      <div className="max-w-7xl mx-auto w-full relative z-10 space-y-12">
        
        {/* Navigation & Header */}
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-8">
          <div>
            <button 
              onClick={() => router.push('/dashboard')}
              className="flex items-center gap-2 mb-6 text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 hover:text-blue-400 transition-colors group"
            >
              <ArrowLeft size={14} className="group-hover:-translate-x-1 transition-transform" />
              Return to Nexus
            </button>
            <div className="flex items-center gap-2 mb-4">
              <Database size={16} className="text-blue-500" />
              <span className="text-[10px] font-black uppercase tracking-[0.4em] text-blue-400">Knowledge Inventory</span>
            </div>
            <h1 className="text-5xl font-black tracking-tighter text-white">Semantic Vault</h1>
            <p className="text-slate-400 font-medium text-xl mt-2 max-w-2xl">
              Centralized repository for institutional knowledge, vector indices, and autonomous data ingestion.
            </p>
          </div>

          <div className="flex items-center gap-3">
             <button 
                onClick={fetchDataSources}
                className="h-14 w-14 rounded-2xl bg-white/5 border border-white/5 flex items-center justify-center text-slate-400 hover:text-white hover:bg-white/10 transition-all group"
                title="Refresh Matrix"
              >
                <RefreshCw size={20} className={loading ? 'animate-spin' : 'group-hover:rotate-180 transition-transform duration-500'} />
              </button>
              <button 
                onClick={() => setIsIngesting(true)}
                className="h-14 px-8 rounded-2xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-black uppercase tracking-widest transition-all shadow-xl shadow-blue-600/20 flex items-center gap-3"
              >
                <CloudUpload size={18} /> Ingest Knowledge
              </button>
          </div>
        </div>

        {/* Ingestion Hub (RESTORED) */}
        {isIngesting && (
          <div className="animate-in slide-in-from-bottom-12 duration-700 glass-obsidian rounded-[3rem] border border-blue-500/20 overflow-hidden shadow-2xl relative">
            <div className="bg-blue-600/10 p-8 border-b border-blue-500/10 flex items-center justify-between">
              <div className="flex items-center gap-4">
                <Sparkles size={20} className="text-blue-400" />
                <h2 className="text-xl font-black text-white uppercase italic tracking-tight">Institutional Ingestion Hub</h2>
              </div>
              <button 
                onClick={() => setIsIngesting(false)}
                className="p-3 rounded-xl bg-white/5 text-slate-400 hover:text-white transition-all uppercase text-[10px] font-black tracking-widest"
              >
                Close Hub
              </button>
            </div>
            <div className="p-10 grid grid-cols-1 md:grid-cols-12 gap-10">
              <div className="md:col-span-4 space-y-6">
                <div className="p-6 bg-white/[0.02] border border-white/5 rounded-3xl">
                  <label className="text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 block mb-4">Target Agent Entity</label>
                  <select 
                    className="w-full bg-black/40 border border-white/10 rounded-2xl px-6 py-4 text-xs font-black uppercase tracking-widest text-white outline-none focus:border-blue-500 transition-all"
                    value={selectedBotId || ''}
                    onChange={(e) => setSelectedBotId(Number(e.target.value))}
                  >
                    {bots.map(bot => (
                      <option key={bot.id} value={bot.id}>{bot.name}</option>
                    ))}
                  </select>
                  <p className="mt-4 text-[10px] text-slate-500 font-bold leading-relaxed px-1">
                    Select the institutional agent that will be grounded with the ingested intelligence vectors.
                  </p>
                </div>
                <div className="p-6 bg-blue-500/5 border border-blue-500/10 rounded-3xl">
                   <h4 className="flex items-center gap-2 text-xs font-black text-blue-400 uppercase tracking-widest mb-3 italic">
                     <ShieldCheck size={14} /> Neural Isolation
                   </h4>
                   <p className="text-[10px] text-slate-400 leading-relaxed font-semibold">
                     All crawled URLs and uploaded documents are processed within the secure sovereign node and encrypted at rest.
                   </p>
                </div>
              </div>
              <div className="md:col-span-8">
                {selectedBotId ? (
                  <KnowledgeConnectors 
                    botId={selectedBotId} 
                    tenantId="institutional" 
                    onSyncStarted={() => {
                      setIsIngesting(false);
                      fetchDataSources();
                    }}
                  />
                ) : (
                  <div className="flex flex-col items-center justify-center h-full opacity-20 py-20">
                     <Activity size={48} className="text-slate-500 mb-4" />
                     <p className="text-xs font-black uppercase tracking-widest">No Active Agents Found</p>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Knowledge Matrix Hub */}
        <div className="glass-obsidian rounded-[3rem] border border-white/5 overflow-hidden shadow-2xl">
          
          {/* Action Bar */}
          <div className="p-8 border-b border-white/5 flex flex-col md:flex-row gap-6 bg-white/[0.02]">
            <div className="relative flex-1 group">
              <Search className="absolute left-6 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-blue-400 transition-colors" size={18} />
              <input 
                type="text"
                placeholder="PROBE KNOWLEDGE VECTORS..."
                className="w-full bg-[#050810] border border-white/5 rounded-2xl pl-14 pr-6 py-4 text-xs font-black tracking-[0.2em] text-white outline-none focus:border-blue-500/50 transition-all placeholder:text-slate-700"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
              />
            </div>
            <div className="flex items-center gap-4">
              <select 
                className="bg-[#050810] border border-white/5 rounded-2xl px-6 py-4 text-[10px] font-black uppercase tracking-widest text-slate-300 outline-none focus:border-blue-500/50 transition-all cursor-pointer"
                value={filterType}
                onChange={(e) => setFilterType(e.target.value as any)}
              >
                <option value="all">Global Matrix</option>
                <option value="file">File Nodes</option>
                <option value="url">URL Nodes</option>
              </select>
            </div>
          </div>

          {/* Matrix Content */}
          <div className="overflow-x-auto custom-scrollbar">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 bg-white/5">
                  <th className="px-10 py-6">Knowledge Node</th>
                  <th className="px-10 py-6">Associated Agent</th>
                  <th className="px-10 py-6">Status</th>
                  <th className="px-10 py-6">Ingestion Date</th>
                  <th className="px-10 py-6 text-right">Control</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {loading ? (
                  <tr>
                    <td colSpan={5} className="px-10 py-24 text-center">
                      <div className="flex flex-col items-center gap-4 opacity-30">
                        <div className="w-8 h-8 border-2 border-blue-500/20 border-t-blue-500 rounded-full animate-spin"></div>
                        <p className="text-[10px] font-black uppercase tracking-[0.4em] text-blue-400">Decrypting Knowledge Matrix...</p>
                      </div>
                    </td>
                  </tr>
                ) : filteredSources.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-10 py-32 text-center">
                      <div className="flex flex-col items-center gap-6 opacity-20">
                        <Database size={48} className="text-slate-500" />
                        <p className="text-sm font-bold text-slate-500 uppercase tracking-widest">No Knowledge Mappings Detected</p>
                      </div>
                    </td>
                  </tr>
                ) : (
                  filteredSources.map((ds) => (
                    <tr key={ds.id} className="group hover:bg-white/[0.03] transition-all duration-300">
                      <td className="px-10 py-8">
                        <div className="flex items-center gap-5">
                          <div className={`w-12 h-12 rounded-xl flex items-center justify-center shrink-0 border transition-transform duration-500 group-hover:scale-110 ${
                            ds.source_type === 'file' 
                              ? 'bg-blue-500/10 border-blue-500/20 text-blue-400'
                              : 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400'
                          }`}>
                            {ds.source_type === 'file' ? <FileText size={20} /> : <Globe size={20} />}
                          </div>
                          <div>
                            <p className="text-[11px] font-black uppercase tracking-widest text-white mb-0.5 max-w-[240px] truncate">
                              {ds.source_name}
                            </p>
                            <div className="flex items-center gap-2">
                              {ds.source_type === 'file' ? (
                                <span className="text-[9px] font-bold text-blue-500/60 uppercase">Local Document</span>
                              ) : (
                                <span className="text-[9px] font-bold text-emerald-500/60 uppercase">Remote Web Node</span>
                              )}
                            </div>
                          </div>
                        </div>
                      </td>
                      <td className="px-10 py-8">
                        <div className="flex items-center gap-2">
                           <div className="w-1.5 h-1.5 rounded-full bg-blue-500/30"></div>
                           <span className="text-[10px] font-black uppercase tracking-widest text-slate-400">{ds.bot_name}</span>
                        </div>
                      </td>
                      <td className="px-10 py-8">
                        <div className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-full border text-[9px] font-black uppercase tracking-widest ${
                          ds.status === 'completed' 
                            ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
                            : ds.status === 'failed' 
                              ? 'bg-red-500/10 text-red-500 border-red-500/20'
                              : 'bg-blue-500/10 text-blue-400 border-blue-500/20 animate-pulse'
                        }`}>
                          <div className={`w-1 h-1 rounded-full ${
                             ds.status === 'completed' ? 'bg-emerald-400' : ds.status === 'failed' ? 'bg-red-500' : 'bg-blue-400'
                          }`}></div>
                          {ds.status}
                        </div>
                      </td>
                      <td className="px-10 py-8">
                        <span className="text-[10px] font-black uppercase tracking-tighter text-slate-500 tabular-nums">
                          {new Date(ds.uploaded_at).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: '2-digit' })}
                        </span>
                      </td>
                      <td className="px-10 py-8 text-right">
                        <button 
                          onClick={() => handleDelete(ds.id)}
                          className="p-3 rounded-xl bg-white/5 text-slate-600 hover:text-red-400 hover:bg-red-500/10 transition-all opacity-0 group-hover:opacity-100"
                        >
                          <Trash2 size={16} />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Legal Disclaimer */}
        <div className="flex items-center justify-center gap-8 opacity-20 py-8">
            <div className="flex items-center gap-3">
              <ShieldCheck size={16} className="text-blue-500" />
              <span className="text-[10px] font-black uppercase tracking-[0.3em] text-white">Encrypted Vector Index</span>
            </div>
            <div className="w-1 h-1 rounded-full bg-white/30"></div>
            <div className="flex items-center gap-3">
              <Sparkles size={16} className="text-blue-500" />
              <span className="text-[10px] font-black uppercase tracking-[0.3em] text-white">Autonomous RAG Engine</span>
            </div>
        </div>
      </div>

      <ConfirmModal
        isOpen={!!deleteId}
        title="Wipe Semantic Node?"
        message="This will permanently delete the knowledge mapping from the institutional grid. This action cannot be reversed."
        confirmLabel="Erase Mapping"
        variant="danger"
        onConfirm={confirmDelete}
        onCancel={() => setDeleteId(null)}
      />
    </div>
  );
}
