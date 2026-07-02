"use client";
import React, { useState } from 'react';
import { 
  Database, 
  MessageSquare, 
  Settings2, 
  ChevronRight, 
  Zap,
  Info,
  ArrowLeft,
  Sparkles,
  ShieldCheck,
  LayoutGrid,
  Globe,
  Cpu
} from 'lucide-react';
import { useRouter } from 'next/navigation';
import ConnectorModal from '@/components/ConnectorModal';
import { ExecutionTools } from '@/components/ExecutionTools';

interface Integration {
  id: string;
  name: string;
  description: string;
  icon: string;
  category: 'enterprise' | 'collaboration' | 'automation';
  status: 'available' | 'coming_soon' | 'connected';
  color: string;
  glow: string;
}

const INTEGRATIONS: Integration[] = [
  {
    id: 'notion',
    name: 'Notion',
    description: 'Sync your workspace pages and databases directly into AI knowledge.',
    icon: '📝',
    category: 'enterprise',
    status: 'available',
    color: 'bg-white/10',
    glow: 'group-hover:shadow-white/5'
  },
  {
    id: 'jira',
    name: 'Jira',
    description: 'Index project issues and documentation for technical support bots.',
    icon: '🟦',
    category: 'enterprise',
    status: 'available',
    color: 'bg-blue-600/20',
    glow: 'group-hover:shadow-blue-500/20'
  },
  {
    id: 'salesforce',
    name: 'Salesforce',
    description: 'Connect CRM data, Cases, and Knowledge articles to your assistant.',
    icon: '☁️',
    category: 'enterprise',
    status: 'available',
    color: 'bg-sky-500/20',
    glow: 'group-hover:shadow-sky-400/20'
  },
  {
    id: 'slack',
    name: 'Slack',
    description: 'Listen to channel conversations and threads in real-time.',
    icon: '💬',
    category: 'collaboration',
    status: 'available',
    color: 'bg-purple-600/20',
    glow: 'group-hover:shadow-purple-500/20'
  },
  {
    id: 'teams',
    name: 'MS Teams',
    description: 'Ingest organization-wide chats and announcements.',
    icon: '👥',
    category: 'collaboration',
    status: 'available',
    color: 'bg-indigo-600/20',
    glow: 'group-hover:shadow-indigo-500/20'
  },
  {
    id: 'whatsapp',
    name: 'WhatsApp',
    description: 'Sync customer conversations via Meta Business API.',
    icon: '📱',
    category: 'collaboration',
    status: 'available',
    color: 'bg-emerald-600/20',
    glow: 'group-hover:shadow-emerald-500/20'
  },
  {
    id: 'zendesk',
    name: 'Zendesk',
    description: 'Sync help articles and resolved support tickets.',
    icon: '🛡️',
    category: 'collaboration',
    status: 'available',
    color: 'bg-teal-700/20',
    glow: 'group-hover:shadow-teal-500/20'
  },
  {
    id: 'gdrive',
    name: 'Google Drive',
    description: 'Recursively index PDF, DocX, and Sheet files from folders.',
    icon: '📁',
    category: 'automation',
    status: 'available',
    color: 'bg-emerald-500/20',
    glow: 'group-hover:shadow-emerald-400/20'
  }
];

export default function IntegrationsPage() {
  const router = useRouter();
  const [selectedConnector, setSelectedConnector] = useState<Integration | null>(null);

  return (
    <div className="min-h-screen bg-[#02040a] p-8 lg:p-12 relative overflow-hidden animate-in fade-in duration-700">
      
      {/* Dynamic Background Accents */}
      <div className="absolute top-[-10%] right-[-10%] w-[50%] h-[50%] bg-blue-600/5 rounded-full blur-[120px]"></div>

      <div className="max-w-7xl mx-auto w-full relative z-10 space-y-12">
        
        {/* Navigation & Header */}
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-8">
          <div>
            <button 
              onClick={() => router.push('/dashboard')}
              className="flex items-center gap-2 mb-6 text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 hover:text-blue-400 transition-colors group"
            >
              <ArrowLeft size={14} className="group-hover:-translate-x-1 transition-transform" />
              Exit Marketplace
            </button>
            <div className="flex items-center gap-2 mb-4">
              <LayoutGrid size={16} className="text-blue-500" />
              <span className="text-[10px] font-black uppercase tracking-[0.4em] text-blue-400">Institutional Marketplace</span>
            </div>
            <h1 className="text-5xl font-black tracking-tighter text-white uppercase">Connectivity Grid</h1>
            <p className="text-slate-400 font-medium text-xl mt-2 max-w-2xl">
              Extend autonomous node intelligence through secure enterprise API handshakes and real-time semantic syncing.
            </p>
          </div>
        </div>

        {/* Integration Categories */}
        <div className="space-y-16">
          
          {/* Enterprise Resource Planning */}
          <section className="space-y-8">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-blue-600/10 flex items-center justify-center text-blue-400 border border-blue-500/20 shadow-lg">
                <Database size={18} />
              </div>
              <h2 className="text-sm font-black uppercase tracking-[0.3em] text-white">Institutional Data Clusters</h2>
            </div>
            
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
              {INTEGRATIONS.filter(i => i.category === 'enterprise').map((int) => (
                <IntegrationCard 
                  key={int.id} 
                  integration={int} 
                  onClick={() => int.status === 'available' && setSelectedConnector(int)}
                />
              ))}
            </div>
          </section>

          {/* Collaboration & Support */}
          <section className="space-y-8">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-purple-600/10 flex items-center justify-center text-purple-400 border border-purple-500/20 shadow-lg">
                <MessageSquare size={18} />
              </div>
              <h2 className="text-sm font-black uppercase tracking-[0.3em] text-white">Communication Hubs</h2>
            </div>
            
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
              {INTEGRATIONS.filter(i => i.category === 'collaboration').map((int) => (
                <IntegrationCard 
                  key={int.id} 
                  integration={int} 
                  onClick={() => int.status === 'available' && setSelectedConnector(int)}
                />
              ))}
            </div>
          </section>

          {/* Autonomous Tooling Section */}
          <ExecutionTools 
            onSelect={(tool) => {
              console.log("Selected Execution Tool:", tool);
              // In secondary phase, trigger standardized auth flow
            }} 
          />
        </div>

        {/* Global Governance Info */}
        <div className="glass-obsidian rounded-[2.5rem] p-10 border border-white/5 flex gap-8 items-center bg-white/[0.01]">
          <div className="w-16 h-16 rounded-2xl bg-blue-600/10 flex items-center justify-center text-blue-500 border border-blue-500/20 shrink-0">
            <ShieldCheck size={32} />
          </div>
          <div>
            <h3 className="text-lg font-black text-white uppercase tracking-tight mb-1">Institutional Data Governance</h3>
            <p className="text-sm text-slate-500 font-medium leading-relaxed">
              All connectivity protocols utilize isolated tenant-level OAuth2 handshakes. Data ingestion is governed by sovereign encryption standards and automated semantic partitioning.
            </p>
          </div>
          <div className="hidden lg:flex items-center gap-6 ml-auto opacity-30">
             <div className="flex flex-col items-end">
                <span className="text-[10px] font-black text-white uppercase tracking-widest">Active Links</span>
                <span className="text-lg font-black text-blue-400">12</span>
             </div>
             <div className="w-px h-10 bg-white/10"></div>
             <div className="flex flex-col items-end">
                <span className="text-[10px] font-black text-white uppercase tracking-widest">Global Health</span>
                <span className="text-lg font-black text-emerald-400">99.8%</span>
             </div>
          </div>
        </div>

      </div>

      {selectedConnector && (
        <ConnectorModal 
          type={selectedConnector.id} 
          name={selectedConnector.name}
          onClose={() => setSelectedConnector(null)} 
        />
      )}
    </div>
  );
}

function IntegrationCard({ 
  integration, 
  onClick 
}: { 
  integration: Integration, 
  onClick: () => void
}) {
  const isSoon = integration.status === 'coming_soon';

  return (
    <div 
      onClick={!isSoon ? onClick : undefined}
      className={`group glass-obsidian p-8 rounded-[2.5rem] border border-white/5 transition-all duration-500 flex flex-col h-full relative overflow-hidden ${
        isSoon 
          ? 'opacity-40 cursor-not-allowed' 
          : 'cursor-pointer hover:border-blue-500/30 hover:-translate-y-2'
      }`}
    >
      <div className={`absolute -inset-1 blur-2xl opacity-0 transition-opacity duration-700 ${integration.glow} group-hover:opacity-100`}></div>
      
      <div className="flex items-center justify-between mb-8 relative z-10">
        <div className={`w-14 h-14 rounded-2xl flex items-center justify-center text-3xl border border-white/5 shadow-inner transition-transform duration-500 group-hover:scale-110 ${integration.color}`}>
          {integration.icon}
        </div>
        {!isSoon && (
          <div className="w-8 h-8 rounded-lg bg-white/5 flex items-center justify-center text-slate-500 group-hover:text-white transition-colors">
            <ChevronRight size={16} className="group-hover:translate-x-0.5 transition-transform" />
          </div>
        )}
      </div>

      <h3 className="text-xl font-black text-white mb-3 tracking-tight uppercase relative z-10">
        {integration.name}
      </h3>
      <p className="text-sm text-slate-500 font-medium leading-relaxed flex-1 relative z-10">
        {integration.description}
      </p>

      {!isSoon && (
        <div className="mt-8 pt-6 border-t border-white/5 flex items-center gap-2 text-[10px] font-black uppercase tracking-[0.2em] text-blue-500 group-hover:text-blue-400 transition-colors relative z-10">
          <Settings2 size={12} /> Configure Link
        </div>
      )}
    </div>
  );
}
