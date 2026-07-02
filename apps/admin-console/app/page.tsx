'use client';
import { useEffect, useState } from 'react';
import { useAuth } from './context/AuthContext';
import MetricsGrid from '../components/MetricsGrid';
import ChartPlaceholder from '../components/ChartPlaceholder';
import AssistantCard from '../components/AssistantCard';
import { useRouter } from 'next/navigation';

interface Bot {
  id: number;
  name: string;
  type?: string;
  data_sources_count?: number;
  conversation_count?: number;
  is_active?: boolean;
}

interface Conversation {
  id: number;
  bot_name?: string;
  last_message?: string;
  updated_at?: string;
}

const BFF = process.env.NEXT_PUBLIC_BFF_URL ?? 'http://localhost:8003';

function timeAgo(dateStr?: string): string {
  if (!dateStr) return '';
  const diff = Date.now() - new Date(dateStr).getTime();
  const m = Math.floor(diff / 60000);
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h ago`;
  return `${Math.floor(h / 24)}d ago`;
}

export default function Dashboard() {
  const { user } = useAuth();
  const router = useRouter();
  const [bots, setBots] = useState<Bot[]>([]);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (!token) { setLoading(false); return; }

    const headers = { Authorization: `Bearer ${token}` };

    Promise.all([
      fetch(`${BFF}/api/bots`, { headers })
        .then((r) => r.ok ? r.json() : { bots: [] })
        .then((d) => Array.isArray(d) ? d : (d.bots ?? [])),
      fetch(`${BFF}/api/conversations?limit=5`, { headers })
        .then((r) => r.ok ? r.json() : [])
        .then((d) => Array.isArray(d) ? d : (d.conversations ?? [])),
    ])
      .then(([botData, convData]) => {
        setBots(botData);
        setConversations(convData);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="p-8 space-y-10 bg-transparent min-h-screen">
      {/* Header Section */}
      <div className="flex flex-col gap-1 px-1">
        <h2 className="text-3xl font-bold text-white tracking-tight">Institutional Overview</h2>
        <p className="text-gray-500 text-sm font-medium">Real-time telemetrics for the Vocalis Agentic Core</p>
      </div>

      {/* Live Metrics Grid */}
      <MetricsGrid />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Activity Intelligence */}
        <div className="lg:col-span-2 glass-obsidian rounded-3xl p-1 overflow-hidden">
          <ChartPlaceholder />
        </div>

        {/* Sidebar widgets */}
        <div className="space-y-6">
          {/* Recent Conversations */}
          <div className="glass-obsidian rounded-3xl p-6 border border-white/5">
            <h3 className="text-[10px] font-bold uppercase tracking-[0.2em] text-gray-500 mb-6 px-1">Recent Intelligence</h3>
            {loading ? (
              <div className="space-y-4">
                {[1, 2, 3].map((i) => (
                  <div key={i} className="animate-pulse flex flex-col gap-2 px-2">
                    <div className="h-2 bg-white/5 rounded w-3/4" />
                    <div className="h-2 bg-white/5 rounded w-1/4" />
                  </div>
                ))}
              </div>
            ) : conversations.length === 0 ? (
              <p className="text-xs text-gray-500 px-2 italic">No active streams detected.</p>
            ) : (
              <div className="space-y-5">
                {conversations.map((c) => (
                  <div key={c.id} className="group px-3 py-3 rounded-2xl transition-all hover:bg-white/5 cursor-pointer">
                    <p className="font-semibold text-sm text-gray-200 group-hover:text-blue-400 transition-colors line-clamp-1">
                      {c.bot_name ?? 'Agent'}
                    </p>
                    <p className="text-xs text-gray-500 mt-1 line-clamp-1 opacity-60">
                      {c.last_message ?? 'Initiating session...'}
                    </p>
                    <div className="flex items-center gap-2 mt-2">
                      <span className="w-1 h-1 bg-blue-500 rounded-full"></span>
                      <p className="text-[10px] text-gray-600 font-bold uppercase tracking-widest">{timeAgo(c.updated_at)}</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Tactical Shortcuts */}
          <div className="glass-obsidian rounded-3xl p-6 border border-white/5">
            <h3 className="text-[10px] font-bold uppercase tracking-[0.2em] text-gray-500 mb-6 px-1">Tactical Actions</h3>
            <div className="space-y-3">
              <button
                className="w-full flex items-center justify-between px-4 py-3 text-[10px] font-bold uppercase tracking-widest rounded-xl bg-white/5 text-gray-400 hover:text-white hover:bg-white/10 transition-all group"
                onClick={() => router.push('/assistant')}
              >
                <span>Live Chat Interface</span>
                <span className="opacity-0 group-hover:opacity-100 transition-opacity">→</span>
              </button>
              <button
                className="w-full flex items-center justify-between px-4 py-3 text-[10px] font-bold uppercase tracking-widest rounded-xl bg-white/5 text-gray-400 hover:text-white hover:bg-white/10 transition-all group"
                onClick={() => router.push('/assistants')}
              >
                <span>Orchestration Manager</span>
                <span className="opacity-0 group-hover:opacity-100 transition-opacity">→</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Agentic Fleet */}
      <div>
        <div className="flex items-center justify-between mb-8 px-1">
          <div className="flex items-baseline gap-3">
            <h3 className="text-xl font-bold text-white tracking-tight">Vocalis Fleet</h3>
            {bots.length > 0 && <span className="text-[10px] font-bold uppercase tracking-widest text-blue-500">{bots.length} Active Nodes</span>}
          </div>
          <button
            className="text-[10px] font-bold uppercase tracking-widest text-gray-500 hover:text-blue-500 transition-colors"
            onClick={() => router.push('/assistants')}
          >
            Management Hub →
          </button>
        </div>

        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {[1, 2].map((i) => (
              <div key={i} className="glass-obsidian rounded-3xl p-8 animate-pulse">
                <div className="h-2 bg-white/5 rounded w-1/4 mb-4" />
                <div className="h-6 bg-white/5 rounded w-2/3" />
              </div>
            ))}
          </div>
        ) : bots.length === 0 ? (
          <div className="glass-obsidian rounded-3xl p-12 text-center border-2 border-dashed border-white/5">
            <p className="text-gray-500 font-medium mb-6">No active agents deployed in the current sector.</p>
            <button
              className="px-8 py-3 bg-blue-600 text-white text-[10px] font-bold uppercase tracking-widest rounded-xl hover:bg-blue-700 transition-all glow-cobalt"
              onClick={() => router.push('/assistants')}
            >
              Initialize Agent
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pb-12">
            {bots.map((bot) => (
              <AssistantCard
                key={bot.id}
                name={bot.name}
                type={bot.type ?? 'Core Agent'}
                dataSources={bot.data_sources_count ?? 0}
                conversationCount={bot.conversation_count}
                isActive={bot.is_active}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
