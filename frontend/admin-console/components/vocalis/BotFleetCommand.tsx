'use client';
import { Bot, Plus, Trash2, Settings, ExternalLink, Share2, LucideIcon } from 'lucide-react';

interface BotData {
  id: number;
  name: string;
  description: string | null;
  conversation_count?: number;
  total_messages?: number;
  last_activity?: string | null;
}

interface BotFleetProps {
  bots: BotData[];
  onCreate: () => void;
  onDelete: (id: number) => void;
  onSelect: (id: number) => void;
}

export default function BotFleetCommand({ bots, onCreate, onDelete, onSelect }: BotFleetProps) {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-indigo-600/20 flex items-center justify-center text-indigo-400">
            <Bot size={20} />
          </div>
          <div>
            <h3 className="text-xl font-black text-white tracking-tight">Bot Fleet Management</h3>
            <p className="text-[10px] font-black uppercase tracking-[0.2em] text-slate-500">Autonomous Agentic Workforce</p>
          </div>
        </div>
        <button 
          onClick={onCreate}
          className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-6 py-3 rounded-2xl text-xs font-black uppercase tracking-widest transition-all shadow-xl shadow-indigo-600/20 active:scale-95"
        >
          <Plus size={16} /> Deploy New Agent
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
        {bots.map((bot) => (
          <div key={bot.id} className="glass-card rounded-3xl p-6 group relative overflow-hidden border border-white/5 hover:border-indigo-500/30 transition-all duration-500">
            
            {/* Background Accent */}
            <div className="absolute -right-12 -top-12 w-32 h-32 bg-indigo-600 opacity-[0.03] group-hover:opacity-[0.08] rounded-full blur-3xl transition-opacity"></div>
            
            <div className="relative z-10">
              <div className="flex items-start justify-between mb-6">
                <div className="w-14 h-14 rounded-2xl bg-slate-900 border border-white/5 flex items-center justify-center text-2xl shadow-inner group-hover:scale-110 transition-transform duration-500">
                  🤖
                </div>
                <div className="flex items-center gap-2">
                  <button onClick={() => onSelect(bot.id)} className="p-2.5 rounded-xl bg-white/5 text-slate-400 hover:text-white hover:bg-white/10 transition-all" title="Settings">
                    <Settings size={16} />
                  </button>
                  <button onClick={() => onDelete(bot.id)} className="p-2.5 rounded-xl bg-white/5 text-slate-500 hover:text-red-400 hover:bg-red-500/10 transition-all" title="Terminate">
                    <Trash2 size={16} />
                  </button>
                </div>
              </div>

              <h4 className="text-lg font-black text-white mb-2 group-hover:text-indigo-400 transition-colors uppercase tracking-tight">{bot.name}</h4>
              <p className="text-xs text-slate-500 line-clamp-2 mb-6 font-medium leading-relaxed">
                {bot.description || "No description provided for this autonomous agent."}
              </p>

              <div className="grid grid-cols-2 gap-4 pt-4 border-t border-white/5">
                <div>
                  <p className="text-[9px] font-black uppercase tracking-widest text-slate-600 mb-1">Conversations</p>
                  <p className="text-sm font-black text-white">{bot.conversation_count || 0}</p>
                </div>
                <div>
                  <p className="text-[9px] font-black uppercase tracking-widest text-slate-600 mb-1">Messages</p>
                  <p className="text-sm font-black text-white">{bot.total_messages || 0}</p>
                </div>
              </div>

              <button 
                onClick={() => onSelect(bot.id)}
                className="w-full mt-6 py-3 rounded-xl bg-white/5 text-xs font-black uppercase tracking-widest text-slate-400 group-hover:bg-indigo-600 group-hover:text-white transition-all duration-500 flex items-center justify-center gap-2"
              >
                Launch Console <ExternalLink size={14} />
              </button>
            </div>
          </div>
        ))}

        {bots.length === 0 && (
          <div className="col-span-full py-20 flex flex-col items-center justify-center border-2 border-dashed border-white/5 rounded-3xl opacity-40">
            <Bot size={48} className="text-slate-500 mb-4" />
            <p className="text-sm font-black uppercase tracking-[0.2em] text-slate-400">No Agents Deployed</p>
          </div>
        )}
      </div>
    </div>
  );
}
