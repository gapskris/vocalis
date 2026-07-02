"use client";
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { 
  ShieldCheck, 
  Database, 
  Users, 
  Activity, 
  TrendingUp, 
  ArrowLeft, 
  MessageSquare,
  Sparkles,
  Search,
  Lock,
  Globe,
  Cpu,
  LayoutGrid
} from 'lucide-react';
import ConversationsList from '../../components/super-admin/ConversationsList';
import ConversationDetail from '../../components/super-admin/ConversationDetail';
import AnalyticsDashboard from '../../components/super-admin/AnalyticsDashboard';
import TenantMetrics from '../../components/super-admin/TenantMetrics';
import FeedbackTrends from '../../components/super-admin/FeedbackTrends';
import UsersManagement from '../../components/super-admin/UsersManagement';

interface Conversation {
  id: number;
  bot_id: number;
  user_id: number;
  tenant_id: number;
  title: string | null;
  message_count: number;
  created_at: string;
  updated_at: string;
}

interface Message {
  id: number;
  conversation_id: number;
  sender: 'user' | 'bot';
  content: string;
  created_at: string;
}

interface ConversationDetail {
  conversation: Conversation & {
    bot: { id: number; name: string };
    user: { id: number; email: string; name: string };
    tenant: { id: number; name: string };
    messages: Message[];
    existing_feedback?: Array<{
      id: number;
      rating: number;
      comment?: string;
      quality_score: number;
      created_at: string;
    }>;
  };
}

type TabType = 'conversations' | 'analytics' | 'tenants' | 'users' | 'trends';

export default function SuperAdminPage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<TabType>('conversations');
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [selectedConversationId, setSelectedConversationId] = useState<number | null>(null);
  const [conversationDetail, setConversationDetail] = useState<ConversationDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isAuthorized, setIsAuthorized] = useState(false);

  useEffect(() => {
    const storedToken = localStorage.getItem('access_token');
    const userRole = localStorage.getItem('user_role');

    if (!storedToken || userRole !== 'super_admin') {
      setError('Sovereign Authorization Required');
      router.push('/login');
      return;
    }

    setToken(storedToken);
    setIsAuthorized(true);
  }, [router]);

  useEffect(() => {
    if (activeTab === 'conversations' && isAuthorized && token) {
      fetchConversations();
    }
  }, [activeTab, isAuthorized, token]);

  const fetchConversations = async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await fetch(
        '/api/proxy/api/super-admin/conversations?skip=0&limit=20',
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) throw new Error(`Communication Error: ${response.statusText}`);
      const data = await response.json();
      setConversations(data.conversations || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Global Link Failure');
    } finally {
      setLoading(false);
    }
  };

  const fetchConversationDetail = async (conversationId: number) => {
    try {
      const response = await fetch(
        `/api/proxy/api/super-admin/conversations/${conversationId}`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );
      if (!response.ok) throw new Error('Data Extraction Failure');
      const data = await response.json();
      setConversationDetail(data);
      setSelectedConversationId(conversationId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Node Access Denied');
    }
  };

  if (!isAuthorized) {
    return (
      <div className="min-h-screen bg-[#02040a] flex items-center justify-center p-8">
        <div className="flex flex-col items-center gap-6 opacity-30 animate-pulse">
           <Lock size={48} className="text-red-500" />
           <p className="text-[10px] font-black uppercase tracking-[0.5em] text-red-400">Verifying Sovereign Credentials...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#02040a] p-8 lg:p-12 relative overflow-hidden animate-in fade-in duration-700">
      
      {/* Sovereign Security Background (Ruby Glow) */}
      <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] bg-red-600/5 rounded-full blur-[140px]"></div>
      <div className="absolute bottom-[-10%] right-[-10%] w-[50%] h-[50%] bg-blue-600/5 rounded-full blur-[140px]"></div>

      <div className="max-w-7xl mx-auto w-full relative z-10 space-y-12">
        
        {/* Navigation & Header */}
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-8">
          <div>
            <button 
              onClick={() => router.push('/dashboard')}
              className="flex items-center gap-2 mb-6 text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 hover:text-red-400 transition-colors group"
            >
              <ArrowLeft size={14} className="group-hover:-translate-x-1 transition-transform" />
              Exit Command Center
            </button>
            <div className="flex items-center gap-2 mb-4">
              <ShieldCheck size={16} className="text-red-500" />
              <span className="text-[10px] font-black uppercase tracking-[0.4em] text-red-500">Global Command Interface</span>
            </div>
            <h1 className="text-5xl font-black tracking-tighter text-white uppercase">Sovereign Control</h1>
            <p className="text-slate-400 font-medium text-xl mt-2 max-w-2xl">
              Monitor cross-tenant orchestration, global telemetry indices, and platform-wide generative infrastructures.
            </p>
          </div>
        </div>

        {/* Institutional Switches (Tabs) */}
        <div className="flex flex-wrap gap-4 border-b border-white/5 pb-8">
          {[
            { id: 'conversations', label: 'Nodes', icon: <Cpu size={16}/> },
            { id: 'analytics', label: 'Telemetry', icon: <Activity size={16}/> },
            { id: 'tenants', label: 'Nexus', icon: <Globe size={16}/> },
            { id: 'users', label: 'Identities', icon: <Users size={16}/> },
            { id: 'trends', label: 'Sentience', icon: <TrendingUp size={16}/> }
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => { setActiveTab(tab.id as TabType); setSelectedConversationId(null); setConversationDetail(null); }}
              className={`flex items-center gap-3 px-8 py-4 rounded-2xl text-[10px] font-black uppercase tracking-[0.25em] transition-all border ${
                activeTab === tab.id 
                  ? 'bg-blue-600 border-blue-500 text-white shadow-xl shadow-blue-600/20' 
                  : 'bg-white/5 border-white/5 text-slate-500 hover:bg-white/10 hover:text-slate-300'
              }`}
            >
              {tab.icon} {tab.label}
            </button>
          ))}
        </div>

        {/* Global Content Grid */}
        <div className="animate-in slide-in-from-bottom-8 duration-700">
          {error && (
            <div className="glass-obsidian p-6 rounded-[2rem] border border-red-500/20 bg-red-500/[0.02] text-red-500 text-[10px] font-black uppercase tracking-widest text-center mb-8">
              {error}
            </div>
          )}

          {activeTab === 'conversations' && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-10">
              <div className="glass-obsidian rounded-[3rem] border border-white/5 overflow-hidden shadow-2xl min-h-[600px] flex flex-col">
                <div className="p-8 border-b border-white/5 flex items-center justify-between bg-white/[0.02]">
                  <h3 className="text-[10px] font-black uppercase tracking-[0.3em] text-slate-400">Ledger Stream</h3>
                  <div className="flex items-center gap-4">
                     <Search size={14} className="text-slate-700" />
                  </div>
                </div>
                <div className="flex-1 overflow-y-auto custom-scrollbar">
                  {loading ? (
                    <div className="flex flex-col items-center justify-center h-full gap-4 opacity-20">
                      <RefreshCw size={32} className="animate-spin text-blue-500" />
                      <p className="text-[10px] font-black tracking-widest uppercase">Syncing Ledger...</p>
                    </div>
                  ) : (
                    <div className="p-4">
                      <ConversationsList
                        conversations={conversations}
                        selectedId={selectedConversationId}
                        onSelectConversation={handleConversationDetail => fetchConversationDetail(handleConversationDetail)}
                      />
                    </div>
                  )}
                </div>
              </div>

              <div className="glass-obsidian rounded-[3rem] border border-white/5 overflow-hidden shadow-2xl min-h-[600px] flex flex-col">
                 <div className="p-8 border-b border-white/5 flex items-center justify-between bg-white/[0.02]">
                  <h3 className="text-[10px] font-black uppercase tracking-[0.3em] text-slate-400">Node Penetration</h3>
                  <div className="flex items-center gap-2">
                     <div className="w-1.5 h-1.5 rounded-full bg-emerald-500"></div>
                     <span className="text-[10px] font-black text-emerald-400 uppercase tracking-widest">Live Monitoring</span>
                  </div>
                </div>
                <div className="flex-1 overflow-y-auto custom-scrollbar">
                  {conversationDetail ? (
                    <div className="p-8">
                      <ConversationDetail
                        detail={conversationDetail}
                        onFeedbackSubmitted={() => { fetchConversations(); if(selectedConversationId) fetchConversationDetail(selectedConversationId); }}
                        token={token || ''}
                      />
                    </div>
                  ) : (
                    <div className="flex flex-col items-center justify-center h-full gap-6 opacity-30">
                       <LayoutGrid size={48} className="text-slate-700" />
                       <p className="text-xs font-black uppercase tracking-widest text-slate-500">Awaiting Node Selection</p>
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          <div className="glass-obsidian rounded-[3rem] border border-white/5 overflow-hidden shadow-2xl">
            {activeTab === 'analytics' && <div className="p-10"><AnalyticsDashboard token={token || ''} /></div>}
            {activeTab === 'tenants' && <div className="p-10"><TenantMetrics token={token || ''} /></div>}
            {activeTab === 'users' && <div className="p-10"><UsersManagement token={token || ''} /></div>}
            {activeTab === 'trends' && <div className="p-10"><FeedbackTrends token={token || ''} /></div>}
          </div>
        </div>

        {/* Security Disclaimer */}
        <div className="flex items-center justify-center gap-12 py-8 opacity-20">
            <div className="flex items-center gap-3">
              <Lock size={18} className="text-red-500" />
              <span className="text-[10px] font-black uppercase tracking-[0.4em] text-white">Sovereign Encryption Level 5</span>
            </div>
            <div className="w-1 h-1 rounded-full bg-white/30"></div>
            <div className="flex items-center gap-3">
              <Sparkles size={18} className="text-blue-500" />
              <span className="text-[10px] font-black uppercase tracking-[0.4em] text-white">Vocalis Core Command v2.0</span>
            </div>
        </div>
      </div>
    </div>
  );
}
