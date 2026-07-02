import { useState, useEffect } from 'react';
import {
  MoreVertical,
  MessageSquare,
  Clock,
  FileText,
  Trash2,
  ExternalLink,
  Edit,
  Users,
  BarChart3,
  Cpu,
  Sparkles,
} from 'lucide-react';
import EditBotModal from './EditBotModal';
import ConfirmModal from './ConfirmModal';

import EnterpriseTooltip from './EnterpriseTooltip';
import { useDesignSystem } from '../app/context/DesignSystemContext';

interface AssistantCardProps {
  name: string;
  description?: string | null;
  type: string;
  dataSources: number;
  conversationCount?: number;
  totalMessages?: number;
  uniqueUsers?: number;
  lastActivity?: string | null;
  popularQueries?: string[];
  onNewChat?: () => void;
  onViewHistory?: () => void;
  onViewDataSources?: () => void;
  onShare?: () => void;
  onDelete?: () => void;
  botId?: number;
  systemPrompt?: string | null;
  provider?: string | null;
  modelName?: string | null;
  apiKey?: string | null;
  isPublic?: boolean;
  allowedOrigins?: string[];
  abTestEnabled?: boolean;
  variantAId?: number | null;
  variantBId?: number | null;
  variantSplit?: number;
  createdAt?: string | null;
  isStealthMode?: boolean;
  onPerformanceView?: () => void;
  isAgentic?: boolean;
  currentStatus?: string;
}

export default function AssistantCard({
  name,
  description,
  type,
  dataSources,
  conversationCount = 0,
  totalMessages = 0,
  uniqueUsers = 0,
  lastActivity,
  popularQueries = [],
  onNewChat,
  onViewHistory,
  onViewDataSources,
  onShare,
  onDelete,
  botId,
  systemPrompt,
  provider,
  modelName,
  apiKey,
  isPublic,
  allowedOrigins,
  abTestEnabled,
  variantAId,
  variantBId,
  variantSplit,
  createdAt,
  isStealthMode = true,
  onPerformanceView,
  isAgentic = true, // Default to true for the Agentic Overhaul WOW factor
  currentStatus = "AI Ready",
}: AssistantCardProps) {
  const { designMode, theme } = useDesignSystem();
  const [showMenu, setShowMenu] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);

  const formatLastActivity = (dateStr: string | null | undefined) => {
    if (!dateStr) return 'Never used';
    const date = new Date(dateStr);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return date.toLocaleDateString();
  };

  return (
    <div
      className={`p-5 card-container group relative ${(showMenu || showEditModal) ? 'z-30' : 'z-0 hover:-translate-y-1 hover:z-40'} ${designMode === 'modern' ? 'hover:bg-slate-50' : 'hover:bg-white/10'}`}
      onMouseLeave={() => setShowMenu(false)}
    >
      {/* Header */}
      <div className="flex items-start justify-between mb-4 min-w-0">
        <div className="flex items-start gap-4 min-w-0">
          <div className={`w-12 h-12 rounded-xl flex items-center justify-center shadow-lg group-hover:scale-110 transition-transform duration-300 overflow-hidden text-center ${designMode === 'modern' ? 'bg-slate-100 border border-slate-300' : 'bg-slate-800 shadow-blue-500/10 border border-white/15'}`}>
            <img src="/bot-icon-clean.png" alt="Assistant" className="w-10 h-10 object-contain mx-auto" />
          </div>
          <div className="min-w-0">
            <h4 className={`text-header-sub truncate transition-colors flex items-center gap-2 ${theme === 'dark' ? 'group-hover:text-blue-200' : 'group-hover:text-blue-600 font-black'}`}>
              {name}
              {isAgentic && (
                <div className="flex items-center gap-1 bg-blue-500/10 border border-blue-500/20 px-1.5 py-0.5 rounded-md">
                  <div className="w-1.5 h-1.5 rounded-full bg-blue-500 animate-pulse shadow-[0_0_10px_rgba(59,130,246,0.8)]"></div>
                  <Cpu size={10} className="text-blue-500" />
                </div>
              )}
            </h4>
            <div className="flex items-center gap-2 mt-2">
              <span className={`text-[10px] px-2 py-0.5 rounded-full font-bold uppercase tracking-wider ${designMode === 'modern' ? 'bg-blue-50 text-blue-600 border border-blue-100' : 'bg-blue-500/10 text-blue-400 border border-blue-500/20'}`}>
                {type}
              </span>
              {createdAt && (
                <span className="text-[10px] text-slate-500 font-medium">
                  Created {new Date(createdAt).toLocaleDateString()}
                </span>
              )}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 relative flex-shrink-0">
          {onNewChat && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onNewChat();
              }}
              className="px-3 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-xl text-sm font-bold transition-all flex items-center justify-center gap-1.5 shadow-lg shadow-blue-600/20"
              title="Start a new chat"
            >
              <MessageSquare size={14} /> 
              <span className="hidden xl:inline">New Chat</span>
            </button>
          )}
          {onPerformanceView && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onPerformanceView();
              }}
              className={`p-2 rounded-xl text-sm font-bold transition-all flex items-center justify-center border ${designMode === 'modern' ? 'bg-indigo-50 border-indigo-200 text-indigo-600 hover:bg-indigo-100' : 'bg-indigo-500/10 border-indigo-500/30 text-indigo-400 hover:bg-indigo-500/20'}`}
              title="View Performance Analytics"
            >
              <BarChart3 size={16} /> 
            </button>
          )}
          <button
            onClick={(e) => {
              e.stopPropagation();
              setShowMenu(!showMenu);
            }}
            className="p-2 rounded-lg hover:bg-white/10 text-slate-400 hover:text-white transition-colors"
          >
            <MoreVertical size={18} />
          </button>

          {showMenu && (
            <div className={`absolute right-0 top-full mt-2 w-48 border rounded-xl shadow-2xl z-20 overflow-hidden py-1 animate-in fade-in zoom-in-95 duration-200 ${designMode === 'modern' ? 'bg-white border-slate-300 shadow-xl' : 'bg-slate-900 border-white/25'}`}>
              {onNewChat && (
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onNewChat();
                  }}
                  className={`w-full text-left px-4 py-2.5 text-sm transition-colors flex items-center gap-2 ${designMode === 'modern' ? 'text-slate-700 hover:bg-slate-100 hover:text-slate-900' : 'text-slate-300 hover:bg-blue-600 hover:text-white'}`}
                >
                  <MessageSquare size={14} /> New Chat
                </button>
              )}
              {onViewHistory && (
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onViewHistory();
                  }}
                  className={`w-full text-left px-4 py-2.5 text-sm transition-colors flex items-center gap-2 ${designMode === 'modern' ? 'text-slate-700 hover:bg-slate-100 hover:text-slate-900' : 'text-slate-300 hover:bg-blue-600 hover:text-white'}`}
                >
                  <Clock size={14} /> View History
                </button>
              )}
              {botId && (
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    setShowEditModal(true);
                    setShowMenu(false);
                  }}
                  className={`w-full text-left px-4 py-2.5 text-sm transition-colors flex items-center gap-2 ${designMode === 'modern' ? 'text-slate-700 hover:bg-slate-100 hover:text-slate-900' : 'text-slate-300 hover:bg-blue-600 hover:text-white'}`}
                >
                  <Edit size={14} /> Edit Settings
                </button>
              )}
              {onShare && (
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onShare();
                    setShowMenu(false);
                  }}
                  className={`w-full text-left px-4 py-2.5 text-sm transition-colors flex items-center gap-2 ${designMode === 'modern' ? 'text-slate-700 hover:bg-slate-100 hover:text-slate-900' : 'text-slate-300 hover:bg-blue-600 hover:text-white'}`}
                >
                  <Users size={14} /> Manage Access
                </button>
              )}
              {onDelete && (
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    setShowDeleteConfirm(true);
                    setShowMenu(false);
                  }}
                  className={`w-full text-left px-4 py-2.5 text-sm transition-colors flex items-center gap-2 border-t mt-1 ${designMode === 'modern' ? 'text-red-500 hover:bg-red-50 border-slate-200' : 'text-red-400 hover:bg-red-500/10 hover:text-red-300 border-white/15'}`}
                >
                  <Trash2 size={14} /> Delete Assistant
                </button>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Stats Grid — 4 columns: Convs | Users | Messages | Knowledge */}
      <div className="grid grid-cols-4 gap-2 mb-4">
        <EnterpriseTooltip 
          title="Conversation Volume" 
          enterpriseContext="Tracks high-level engagement sessions, helping identify which business processes are being most frequently automated."
          customerContext="Indicates a trusted assistant that is regularly used to solve user problems."
          className="w-full"
        >
          <div 
            onClick={(e) => {
              e.stopPropagation();
              if (onViewHistory) onViewHistory();
            }}
            className={`bg-blue-500/5 border border-blue-500/25 rounded-lg p-2.5 h-full ${onViewHistory ? 'cursor-pointer hover:bg-blue-500/10 transition-colors' : ''}`}
          >
            <div className="flex items-center justify-between mb-1">
              <p className="text-label-caps text-blue-400">Convs</p>
              {onViewHistory && <Clock size={8} className="text-blue-500" />}
            </div>
            <p className={`text-lg font-bold ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>{conversationCount}</p>
          </div>
        </EnterpriseTooltip>

        <EnterpriseTooltip 
          title="Unique Users" 
          enterpriseContext="Total number of distinct people who have interacted with this assistant (organisational members + anonymous visitors). A measure of true reach and adoption breadth."
          customerContext="Shows how many different individuals have found this assistant useful, regardless of whether they have an account."
          className="w-full"
        >
          <div className="bg-orange-500/5 border border-orange-500/20 rounded-lg p-2.5 h-full">
            <div className="flex items-center justify-between mb-1">
              <p className="text-label-caps text-orange-400">Users</p>
              <Users size={8} className="text-orange-500" />
            </div>
            <p className={`text-lg font-bold ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>{uniqueUsers}</p>
          </div>
        </EnterpriseTooltip>

        <EnterpriseTooltip 
          title="Message Interaction" 
          enterpriseContext="Granular metric for depth of engagement; high message counts signify complex problem-solving and deep user-AI collaboration."
          customerContext="Reflects the AI's ability to maintain meaningful, multi-turn conversations to reach a solution."
          className="w-full"
        >
          <div className="bg-purple-500/5 border border-purple-500/10 rounded-lg p-2.5 h-full">
            <p className="text-label-caps text-purple-400 mb-1">Msgs</p>
            <p className={`text-lg font-bold ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>{totalMessages}</p>
          </div>
        </EnterpriseTooltip>

        <EnterpriseTooltip 
          title="Knowledge Depth" 
          enterpriseContext="Specifies the volume of proprietary enterprise data this assistant is trained on via RAG, ensuring domain-specific accuracy."
          customerContext="Guarantees that the assistant has read the latest manuals, policies, and documents to provide correct info."
          className="w-full"
        >
          <div
            onClick={(e) => {
              e.stopPropagation();
              if (onViewDataSources) onViewDataSources();
            }}
            className={`bg-emerald-500/5 border border-emerald-500/10 rounded-lg p-2.5 h-full ${onViewDataSources ? 'cursor-pointer hover:bg-emerald-500/10 transition-colors' : ''}`}
          >
            <div className="flex items-center justify-between mb-1">
              <p className="text-label-caps text-emerald-400">Docs</p>
              {onViewDataSources && <ExternalLink size={8} className="text-emerald-500" />}
            </div>
            <p className={`text-lg font-bold ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>{dataSources}</p>
          </div>
        </EnterpriseTooltip>
      </div>

      {/* Popular Queries */}
      {popularQueries.length > 0 && (
        <div className="mb-4">
          <p className="text-label-caps text-slate-500 mb-2">
            Popular Queries
          </p>
          <div className="flex flex-wrap gap-2 max-h-[100px] overflow-y-auto custom-scrollbar">
            {popularQueries.slice(0, 3).map((query, i) => (
              <span
                key={i}
                className="text-xs bg-slate-800 text-slate-300 px-2 py-1 rounded-md border border-slate-700 whitespace-nowrap"
              >
                {query}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Footer Info */}
      <div className={`pt-3 mt-auto border-t flex items-center justify-between text-xs text-slate-500 ${designMode === 'modern' ? 'border-slate-200' : 'border-white/15'}`}>
        <div className="flex items-center gap-2">
          {isAgentic ? (
            <div className={`flex items-center gap-1.5 px-2 py-0.5 rounded-full border ${theme === 'dark' ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400' : 'bg-emerald-50 text-emerald-600 border-emerald-200'}`}>
              <Sparkles size={10} className="animate-spin-slow" />
              <span className="text-[9px] font-black uppercase tracking-wider">{currentStatus}</span>
            </div>
          ) : (
            <>
              <span className={`w-1.5 h-1.5 rounded-full ${theme === 'dark' ? 'bg-slate-500' : 'bg-slate-300'}`}></span>
              <span className="text-[10px] uppercase font-bold tracking-wider">{type}</span>
            </>
          )}
        </div>
        <div className="flex items-center gap-1.5 opacity-70">
          <Clock size={12} />
          <span>{formatLastActivity(lastActivity)}</span>
        </div>
      </div>

      {botId && showEditModal && (
        <EditBotModal
          botId={botId}
          currentName={name}
          currentDescription={description}
          currentSystemPrompt={systemPrompt}
          currentProvider={provider}
          currentModel={modelName}
          currentApiKey={apiKey}
          currentIsPublic={isPublic}
          currentAllowedOrigins={allowedOrigins}
          currentAbTestEnabled={abTestEnabled}
          currentVariantAId={variantAId}
          currentVariantBId={variantBId}
          currentVariantSplit={variantSplit}
          onClose={() => setShowEditModal(false)}
          onSuccess={() => window.location.reload()}
          isStealthMode={isStealthMode}
        />
      )}

      <ConfirmModal
        isOpen={showDeleteConfirm}
        title="Delete Assistant?"
        message={<>Are you sure you want to delete <span className="font-bold">&quot;{name}&quot;</span> and all of its conversation history? This action cannot be undone.</>}
        confirmLabel="Delete Assistant"
        variant="danger"
        onConfirm={() => {
          setShowDeleteConfirm(false);
          onDelete?.();
        }}
        onCancel={() => setShowDeleteConfirm(false)}
      />
    </div>
  );
}
