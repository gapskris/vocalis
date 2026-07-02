"use client";
import { useState, useEffect } from 'react';
import { fetchWithAuth } from '@/lib/api';
import { 
  Key, 
  Copy, 
  Trash2, 
  Plus, 
  Info, 
  RefreshCw, 
  ShieldCheck, 
  Lock, 
  ArrowLeft, 
  Sparkles,
  ChevronRight,
  Fingerprint
} from 'lucide-react';
import { useRouter } from 'next/navigation';
import { useToast } from '@/hooks/useToast';
import ConfirmModal from '@/components/ConfirmModal';

interface ApiKey {
  id: number;
  name: string;
  key: string;
  created_at: string;
  status: string;
}

export default function ApiKeysPage() {
  const router = useRouter();
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [loading, setLoading] = useState(true);
  const [copiedId, setCopiedId] = useState<number | string | null>(null);
  const [newKeyData, setNewKeyData] = useState<{name: string, key: string} | null>(null);
  const [deleteKeyId, setDeleteKeyId] = useState<number | null>(null);
  const toast = useToast();

  useEffect(() => {
    fetchKeys();
  }, []);

  async function fetchKeys() {
    setLoading(true);
    try {
      const response = await fetchWithAuth('/api/proxy/api/tenant/api-keys');
      if (response.ok) {
        setKeys(await response.json());
      }
    } catch (error) {
      console.error('Error fetching API keys:', error);
    } finally {
      setLoading(false);
    }
  }

  async function handleCreate() {
    const name = prompt('Designate a name for this Institutional Key (e.g., "Production Core"):');
    if (!name || !name.trim()) return;

    try {
      const response = await fetchWithAuth('/api/proxy/api/tenant/api-keys', {
        method: 'POST',
        body: JSON.stringify({ name: name.trim() })
      });

      if (response.ok) {
        const data = await response.json();
        setNewKeyData({ name: data.name, key: data.key });
        fetchKeys();
      } else {
        toast.error('Failed to synthesize Credential.');
      }
    } catch (error) {
      console.error('Error creating API key:', error);
    }
  }

  async function confirmDeleteKey() {
    if (!deleteKeyId) return;
    const id = deleteKeyId;
    setDeleteKeyId(null);
    try {
      const response = await fetchWithAuth(`/api/proxy/api/tenant/api-keys/${id}`, {
        method: 'DELETE'
      });
      if (response.ok) {
        setKeys(prev => prev.filter(k => k.id !== id));
        toast.success("Credential revoked successfully.");
      }
    } catch (error) {
      console.error('Error deleting key:', error);
    }
  }

  const copyToClipboard = (text: string, id: number | string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
    toast.success("Copied to Secure Clipboard");
  };

  return (
    <div className="min-h-screen bg-[#02040a] p-8 lg:p-12 relative overflow-hidden animate-in fade-in duration-700">
      
      {/* Dynamic Background Accents */}
      <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] bg-blue-600/5 rounded-full blur-[120px]"></div>

      <div className="max-w-5xl mx-auto w-full relative z-10 space-y-12">
        
        {/* Navigation & Header */}
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-8">
          <div>
            <button 
              onClick={() => router.push('/dashboard')}
              className="flex items-center gap-2 mb-6 text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 hover:text-blue-400 transition-colors group"
            >
              <ArrowLeft size={14} className="group-hover:-translate-x-1 transition-transform" />
              Return to Nexus
            </button>
            <div className="flex items-center gap-2 mb-4">
              <Lock size={16} className="text-blue-500" />
              <span className="text-[10px] font-black uppercase tracking-[0.4em] text-blue-400">Security & Access Control</span>
            </div>
            <h1 className="text-5xl font-black tracking-tighter text-white uppercase">Credential Vault</h1>
            <p className="text-slate-400 font-medium text-xl mt-2 max-w-2xl">
              Manage sovereign encryption keys and service credentials for the Vocalis Institutional API.
            </p>
          </div>

          <button 
            onClick={handleCreate}
            className="h-14 px-8 rounded-2xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-black uppercase tracking-widest transition-all shadow-xl shadow-blue-600/20 flex items-center gap-3 active:scale-95"
          >
            <Plus size={18} /> Initialize New Key
          </button>
        </div>

        {/* New Key Modal (Vocalis Style) */}
        {newKeyData && (
          <div className="fixed inset-0 bg-[#02040a]/90 backdrop-blur-xl z-50 flex items-center justify-center p-6">
            <div className="glass-obsidian rounded-[3rem] border border-white/5 p-12 max-w-lg w-full shadow-2xl animate-in zoom-in-95 duration-500">
              <div className="w-20 h-20 rounded-[1.5rem] bg-emerald-500/10 flex items-center justify-center mb-8 border border-emerald-500/20 text-emerald-400 animate-pulse">
                <Key size={40} />
              </div>
              <h3 className="text-3xl font-black text-white mb-3 tracking-tight">Key Synthesized</h3>
              <p className="text-slate-500 font-medium leading-relaxed mb-10">
                Excellent. This institutional credential will only be displayed once. Archive it in your secure vault immediately.
              </p>
              
              <div className="bg-[#050810] border border-white/5 rounded-[1.5rem] p-6 mb-10 group relative transition-all hover:border-blue-500/30">
                <code className="text-blue-400 font-mono font-black text-sm break-all block pr-12">{newKeyData.key}</code>
                <button 
                  onClick={() => copyToClipboard(newKeyData.key, 'new')}
                  className="absolute right-4 top-1/2 -translate-y-1/2 p-3 rounded-xl bg-white/5 text-slate-400 hover:text-white transition-all shadow-lg"
                >
                  <Copy size={18} />
                </button>
              </div>

              <button 
                onClick={() => setNewKeyData(null)}
                className="w-full py-6 bg-blue-600 hover:bg-blue-500 text-white rounded-[1.5rem] text-xs font-black uppercase tracking-[0.4em] transition-all"
              >
                Archive Complete
              </button>
            </div>
          </div>
        )}

        {/* Security Alert */}
        <div className="glass-obsidian rounded-[2.5rem] p-10 border border-white/5 flex gap-8 items-center bg-blue-600/[0.02]">
          <div className="w-16 h-16 rounded-2xl bg-blue-600/10 flex items-center justify-center text-blue-500 border border-blue-500/20 shrink-0">
            <ShieldCheck size={32} />
          </div>
          <div>
            <h3 className="text-lg font-black text-white uppercase tracking-tight mb-1">Credential Sovereignty</h3>
            <p className="text-sm text-slate-500 font-medium leading-relaxed">
              API keys provide full administrative access to your institutional grid. Vocalis never stores plaintext keys; revocation is permanent and immediate across all nodes.
            </p>
          </div>
        </div>

        {/* Credential Matrix */}
        <div className="space-y-6">
          {loading ? (
             <div className="flex flex-col items-center justify-center py-24 gap-4 opacity-30">
                <RefreshCw size={32} className="text-blue-500 animate-spin" />
                <p className="text-[10px] font-black uppercase tracking-[0.4em] text-blue-400">Verifying Security Handshakes...</p>
             </div>
          ) : keys.length === 0 ? (
            <div className="glass-obsidian rounded-[3rem] p-24 text-center border-dashed border-2 border-white/5">
              <Fingerprint size={48} className="text-slate-700 mb-6 mx-auto" />
              <h3 className="text-2xl font-black text-white mb-2 uppercase tracking-tighter">No Credentials Detected</h3>
              <p className="text-sm text-slate-500 font-medium">Initialize your first key to enable external API orchestration.</p>
            </div>
          ) : (
            keys.map((key) => (
              <div key={key.id} className="glass-obsidian rounded-[2.5rem] p-8 border border-white/5 hover:border-blue-500/30 transition-all duration-500 group flex flex-col md:flex-row md:items-center justify-between gap-8">
                <div className="flex-1 space-y-4">
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 rounded-xl bg-white/5 border border-white/5 flex items-center justify-center text-slate-400 group-hover:scale-110 transition-transform">
                      <Key size={20} />
                    </div>
                    <div>
                      <h3 className="text-lg font-black text-white uppercase tracking-tight">{key.name}</h3>
                      <div className="flex items-center gap-3 mt-1">
                        <span className="text-[9px] font-black uppercase tracking-widest text-emerald-400 flex items-center gap-1.5">
                           <div className="w-1 h-1 rounded-full bg-emerald-500 animate-pulse"></div> Active Link
                        </span>
                        <div className="w-px h-2 bg-white/10"></div>
                        <span className="text-[9px] font-bold text-slate-500 uppercase">Deployed {new Date(key.created_at).toLocaleDateString()}</span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="bg-[#050810] border border-white/5 rounded-2xl px-6 py-4 flex items-center justify-between relative overflow-hidden group/key transition-all hover:bg-white/[0.01]">
                    <code className="text-xs font-mono font-black text-slate-600 truncate max-w-sm">{key.key}</code>
                    <div className="flex items-center gap-3">
                       <button 
                        onClick={() => copyToClipboard(key.key, key.id)}
                        className="text-[9px] font-black uppercase tracking-widest text-blue-500 hover:text-white transition-colors"
                      >
                         {copiedId === key.id ? 'VERIFIED' : 'COPY KEY'}
                      </button>
                    </div>
                    {/* Security Overlay */}
                    <div className="absolute inset-x-0 bottom-0 h-0.5 bg-blue-500/10 group-hover/key:bg-blue-500/30 transition-all"></div>
                  </div>
                </div>

                <div className="flex items-center gap-6">
                   <div className="hidden md:block w-px h-12 bg-white/5"></div>
                   <button 
                    onClick={() => handleDelete(key.id)}
                    className="h-14 w-14 rounded-2xl bg-white/5 border border-white/5 text-slate-600 hover:text-red-400 hover:bg-red-500/10 transition-all opacity-0 group-hover:opacity-100 flex items-center justify-center"
                    title="REVOKE CREDENTIAL"
                  >
                    <Trash2 size={20} />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Footer Design Accents */}
        <div className="flex items-center justify-center gap-8 opacity-20 py-8">
            <div className="flex items-center gap-3">
              <ShieldCheck size={16} className="text-blue-500" />
              <span className="text-[10px] font-black uppercase tracking-[0.3em] text-white">Encrypted at Rest</span>
            </div>
            <div className="w-1 h-1 rounded-full bg-white/30"></div>
            <div className="flex items-center gap-3">
              <Sparkles size={16} className="text-blue-500" />
              <span className="text-[10px] font-black uppercase tracking-[0.3em] text-white">Vocalis Core v2.0</span>
            </div>
        </div>
      </div>

      <ConfirmModal
        isOpen={!!deleteKeyId}
        title="Revoke Credential Node?"
        message="This action will immediately disable any applications utilizing this institutional key. This cannot be undone."
        confirmLabel="Revoke Key"
        variant="danger"
        onConfirm={confirmDeleteKey}
        onCancel={() => setDeleteKeyId(null)}
      />
    </div>
  );
}
