import React from 'react';
import { 
  Slack, 
  Mail, 
  Calendar, 
  MessageSquare, 
  Database,
  ArrowUpRight,
  ShieldCheck,
  Zap
} from 'lucide-react';

interface ExecutionTool {
  id: string;
  name: string;
  description: string;
  status: 'active' | 'beta' | 'coming_soon';
  icon: React.ReactNode;
  provider: string;
}

const TOOLS: ExecutionTool[] = [
  {
    id: 'slack_write',
    name: 'Slack Connector',
    description: 'Autonomous ready-made integration for Slack channels and threads.',
    status: 'active',
    icon: <Slack className="text-purple-400" />,
    provider: 'N8N / LangChain Community'
  },
  {
    id: 'outlook_mail',
    name: 'Outlook Connector',
    description: 'Enterprise integration for institutional email and drafts.',
    status: 'active',
    icon: <Mail className="text-blue-400" />,
    provider: 'N8N / LangChain Community'
  },
  {
    id: 'salesforce_act',
    name: 'Salesforce Connector',
    description: 'Ready-made CRM integration for Case and Lead management.',
    status: 'active',
    icon: <Database className="text-sky-400" />,
    provider: 'N8N / LangChain Community'
  },
  {
    id: 'outlook_calendar',
    name: 'Calendar Connector',
    description: 'Standardized scheduling for clinical staff and resources.',
    status: 'active',
    icon: <Calendar className="text-indigo-400" />,
    provider: 'N8N / LangChain Community'
  }
];

export function ExecutionTools({ onSelect }: { onSelect: (tool: any) => void }) {
  return (
    <div className="space-y-12">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-amber-600/10 flex items-center justify-center text-amber-500 border border-amber-500/20 shadow-lg glow-amber">
          <Zap size={18} />
        </div>
        <h2 className="text-sm font-black uppercase tracking-[0.3em] text-white">Enterprise Connectors (Execution)</h2>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        {TOOLS.map((tool) => (
          <div 
            key={tool.id}
            onClick={() => tool.status !== 'coming_soon' && onSelect(tool)}
            className={`group glass-obsidian p-8 rounded-[2.5rem] border border-white/5 transition-all duration-500 flex items-center justify-between relative overflow-hidden ${
              tool.status === 'coming_soon' ? 'opacity-40 cursor-not-allowed' : 'cursor-pointer hover:border-amber-500/30'
            }`}
          >
            <div className="flex items-center gap-6 relative z-10">
              <div className="w-16 h-16 rounded-2xl bg-white/5 flex items-center justify-center text-2xl border border-white/5 shadow-inner transition-transform duration-500 group-hover:scale-110">
                {tool.icon}
              </div>
              <div>
                <h3 className="text-xl font-black text-white tracking-tight uppercase group-hover:text-amber-400 transition-colors">
                  {tool.name}
                </h3>
                <p className="text-xs text-slate-500 font-medium mt-1 uppercase tracking-widest">{tool.provider}</p>
                <p className="text-sm text-slate-500 mt-2 line-clamp-1 max-w-[280px]">{tool.description}</p>
              </div>
            </div>

            <div className="flex flex-col items-end gap-2 relative z-10">
               <span className={`px-2 py-0.5 rounded-full text-[8px] font-black uppercase tracking-widest ${
                 tool.status === 'active' ? 'bg-emerald-500/20 text-emerald-400' : 
                 tool.status === 'beta' ? 'bg-amber-500/20 text-amber-400' : 'bg-white/5 text-white/20'
               }`}>
                 {tool.status.replace('_', ' ')}
               </span>
               <div className="w-8 h-8 rounded-lg bg-white/5 flex items-center justify-center text-slate-500 group-hover:text-white transition-colors">
                  <ArrowUpRight size={16} />
               </div>
            </div>
          </div>
        ))}
      </div>

      <div className="glass-obsidian rounded-[2rem] p-6 border border-amber-500/10 bg-amber-500/[0.02] flex items-center gap-4">
        <ShieldCheck className="text-amber-500" size={24} />
        <p className="text-xs text-slate-500 font-medium leading-relaxed">
          The <span className="text-amber-500">Autonomous Execution Layer</span> requires elevated IAM permissions. All actions performed by tools are logged in the <strong>Audit Ledger</strong> with full request/response transparency.
        </p>
      </div>
    </div>
  );
}
