"use client";

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { fetchWithAuth } from '@/lib/api';
import { 
  MessageSquare, 
  Clock, 
  ArrowLeft, 
  Search, 
  Trash2, 
  Bot, 
  Sparkles, 
  ChevronRight,
  Database,
  ShieldCheck,
  History
} from 'lucide-react';
import ConfirmModal from '@/components/ConfirmModal';

interface Conversation {
  id: number;
  bot_id: number;
  bot_name: string;
  title: string | null;
  updated_at: string;
  message_count?: number;
}

export default function ConversationsPage() {
  const router = useRouter();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [bots, setBots] = useState<{id: number, name: string}[]>([]);
  const [selectedBotId, setSelectedBotId] = useState<string>('all');
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [deleteConvId, setDeleteConvId] = useState<number | null>(null);

  useEffect(() => {
    fetchBots();
    fetchConversations();
  }, []);

  async function fetchBots() {
    try {
      const response = await fetchWithAuth('/api/proxy/api/bots', { method: 'GET' });
      if (response.ok) setBots(await response.json());
    } catch (error) {
      console.error('Error fetching bots:', error);
    }
  }

  async function fetchConversations() {
    try {
      const response = await fetchWithAuth('/api/proxy/api/conversations', { method: 'GET' });
      if (response.ok) {
        const data = await response.json();
        setConversations(data.sort((a: any, b: any) => 
          new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime()
        ));
      }
    } catch (error) {
      console.error('Error fetching conversations:', error);
    } finally {
      setLoading(false);
    }
  }

  async function confirmDeleteConversation() {
    if (!deleteConvId) return;
    const id = deleteConvId;
    setDeleteConvId(null);
    try {
      const response = await fetchWithAuth(`/api/proxy/api/conversations/${id}`, { method: 'DELETE' });
      if (response.ok) {
        setConversations(prev => prev.filter(c => c.id !== id));
      }
    } catch (error) {
      console.error('Error deleting conversation:', error);
    }
  }

  const filteredConversations = conversations.filter(c => {
    const matchesSearch = (c.title || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
                         (c.bot_name || '').toLowerCase().includes(searchQuery.toLowerCase());
    const matchesBot = selectedBotId === 'all' || c.bot_id === parseInt(selectedBotId);
    return matchesSearch && matchesBot;
  });

  function formatTime(dateStr: string) {
    const date = new Date(dateStr);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);
    
    if (diffHours < 1) return 'Active Now';
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return date.toLocaleDateString();
  }

  return (
    <div className="min-h-screen bg-[#02040a] p-8 lg:p-12 relative overflow-hidden animate-in fade-in duration-700">
      
      {/* Dynamic Background Accents */}
      <div className="absolute top-[-10%] right-[-10%] w-[50%] h-[50%] bg-indigo-600/5 rounded-full blur-[120px]"></div>

      <div className="max-w-7xl mx-auto w-full relative z-10 space-y-12">
        
        {/* Navigation & Header */}
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-8">
          <div>
            <button 
              onClick={() => router.push('/dashboard')}
              className="flex items-center gap-2 mb-6 text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 hover:text-blue-400 transition-colors group"
            >
              <ArrowLeft size={14} className="group-hover:-translate-x-1 transition-transform" />
              Back to Nexus
            </button>
            <div className="flex items-center gap-2 mb-4">
              <History size={16} className="text-blue-500" />
              <span className="text-[10px] font-black uppercase tracking-[0.4em] text-blue-400">Institutional Archives</span>
            </div>
            <h1 className="text-5xl font-black tracking-tighter text-white">Conversation Vault</h1>
            <p className="text-slate-400 font-medium text-xl mt-2 max-w-2xl">
              Secure ledger of all autonomous node interactions and semantic history.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-center gap-4">
            {/* Bot Filter */}
            <div className="relative w-full sm:w-64 group">
              <Bot className="absolute left-5 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-blue-400 transition-colors" size={16} />
              <select
                value={selectedBotId}
                onChange={(e) => setSelectedBotId(e.target.value)}
                className="w-full appearance-none bg-white/5 border border-white/5 rounded-2xl pl-12 pr-10 py-4 text-xs font-black uppercase tracking-widest text-white outline-none focus:border-blue-500/50 transition-all transition-colors cursor-pointer"
              >
                <option value="all">All Agents</option>
                {bots.map((bot) => (
                  <option key={bot.id} value={bot.id.toString()}>{bot.name.toUpperCase()}</option>
                ))}
              </select>
            </div>

            {/* Search */}
            <div className="relative w-full sm:w-80 group">
              <Search className="absolute left-5 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-blue-400 transition-colors" size={16} />
              <input 
                type="text"
                placeholder="SEARCH LEDGER..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-white/5 border border-white/5 rounded-2xl pl-12 pr-6 py-4 text-xs font-black tracking-[0.2em] text-white outline-none focus:border-blue-500/50 transition-all placeholder:text-slate-700"
              />
            </div>
          </div>
        </div>

        {/* List Matrix */}
        {loading ? (
          <div className="flex flex-col items-center justify-center py-32 gap-6 opacity-30">
            <div className="w-12 h-12 border-4 border-blue-600/20 border-t-blue-600 rounded-full animate-spin"></div>
            <p className="text-[10px] font-black uppercase tracking-[0.4em] text-blue-400 animate-pulse">Scanning Secure Storage...</p>
          </div>
        ) : filteredConversations.length === 0 ? (
          <div className="glass-obsidian rounded-[3rem] p-24 flex flex-col items-center justify-center text-center border-dashed border-2 border-white/5">
            <Database size={48} className="text-slate-600 mb-6" />
            <h3 className="text-2xl font-black text-white mb-2 uppercase tracking-tighter">Archive Empty</h3>
            <p className="text-sm text-slate-500 max-w-sm font-medium">No interaction logs found matching your semantic filter.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {filteredConversations.map((conv) => (
              <div 
                key={conv.id}
                onClick={() => router.push(`/assistant?bot_id=${conv.bot_id}&conversation_id=${conv.id}`)}
                className="glass-obsidian rounded-[2.5rem] p-8 border border-white/5 hover:border-blue-500/30 transition-all duration-500 cursor-pointer group relative overflow-hidden flex flex-col"
              >
                <div className="absolute top-0 right-0 p-8 opacity-0 group-hover:opacity-10 scale-50 group-hover:scale-100 transition-all">
                  <Sparkles size={64} className="text-blue-400" />
                </div>

                <div className="flex items-start justify-between mb-8">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-blue-600/10 flex items-center justify-center text-blue-400 border border-blue-500/20 group-hover:scale-110 transition-transform">
                      <Bot size={20} />
                    </div>
                    <div>
                      <p className="text-[9px] font-black uppercase tracking-widest text-slate-500 mb-0.5">Agent Node</p>
                      <p className="text-xs font-black text-white uppercase tracking-tight">{conv.bot_name}</p>
                    </div>
                  </div>
                  <button
                    onClick={(e) => { e.stopPropagation(); setDeleteConvId(conv.id); }}
                    className="p-3 rounded-xl bg-white/5 text-slate-600 hover:text-red-400 hover:bg-red-500/10 transition-all opacity-0 group-hover:opacity-100"
                  >
                    <Trash2 size={16} />
                  </button>
                </div>

                <h4 className="text-xl font-black text-white mb-8 group-hover:text-blue-400 transition-colors line-clamp-2 uppercase tracking-tight leading-tight">
                  {conv.title || 'Untitled Session'}
                </h4>

                <div className="mt-auto pt-6 border-t border-white/5 flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div className="flex items-center gap-1.5 text-[9px] font-black text-slate-500 uppercase tracking-widest">
                      <MessageSquare size={12} className="text-blue-500" /> {conv.message_count || 0} MESSAGES
                    </div>
                  </div>
                  <div className="flex items-center gap-2 text-[9px] font-black text-blue-500 uppercase tracking-widest">
                    <Clock size={12} /> {formatTime(conv.updated_at)}
                  </div>
                </div>
                
                <div className="absolute bottom-6 right-8 flex items-center gap-2 text-blue-400 text-[10px] font-black uppercase tracking-widest translate-x-4 opacity-0 group-hover:translate-x-0 group-hover:opacity-100 transition-all">
                  OPEN VAULT <ChevronRight size={14} />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <ConfirmModal
        isOpen={!!deleteConvId}
        title="Wipe Session Data?"
        message="This will permanently delete the conversation log from the institutional vault."
        confirmLabel="Erase Data"
        variant="danger"
        onConfirm={confirmDeleteConversation}
        onCancel={() => setDeleteConvId(null)}
      />
    </div>
  );
}
