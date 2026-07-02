import { useState } from 'react';
import EnterpriseTooltip from './EnterpriseTooltip';
import { useDesignSystem } from '../app/context/DesignSystemContext';
import { TrendingUp, MessageSquare, AlertTriangle, CheckCircle, RefreshCcw, Tag, ArrowRight, Sparkles } from 'lucide-react';
import { fetchWithAuth } from '@/lib/api';

interface TrendAnalysisProps {
  latestTrend?: {
    summary: string;
    gap_analysis: string;
    date: string;
    top_issues?: string[];
  };
  labelSentiment?: Record<string, number>;
}

export default function TrendAnalysis({ latestTrend, labelSentiment = {} }: TrendAnalysisProps) {
  const { designMode } = useDesignSystem();
  const totalSentiment = Object.values(labelSentiment).reduce((a, b) => a + b, 0);
  const [isSyncing, setIsSyncing] = useState(false);
  const [syncMessage, setSyncMessage] = useState('');

  const getPercentage = (val: number) => {
    if (totalSentiment === 0) return 0;
    return Math.round((val / totalSentiment) * 100);
  };

  // Phase 23: Frustration trend indicator (compare Frustrated vs Satisfied)
  const frustratedPct = getPercentage(labelSentiment['Frustrated'] || 0);
  const satisfiedPct = getPercentage(labelSentiment['Satisfied'] || 0);
  const sentimentHealth = satisfiedPct > frustratedPct ? 'positive' : frustratedPct > satisfiedPct ? 'negative' : 'neutral';
  const healthColor = designMode === 'modern'
    ? (sentimentHealth === 'positive' ? 'text-emerald-600' : sentimentHealth === 'negative' ? 'text-rose-600' : 'text-slate-500')
    : (sentimentHealth === 'positive' ? 'text-green-400' : sentimentHealth === 'negative' ? 'text-red-400' : 'text-slate-400');
  const healthIcon = sentimentHealth === 'positive' ? '↑' : sentimentHealth === 'negative' ? '↓' : '→';

  // Phase 23: Parse top_issues from backend
  const topIssues: string[] = latestTrend?.top_issues || [];

  // Phase 23: Manual re-analysis trigger
  async function handleRefreshAnalysis() {
    setIsSyncing(true);
    setSyncMessage('');
    try {
      const resp = await fetchWithAuth('/api/proxy/api/tenant/analytics/trigger-sync', { method: 'POST' });
      if (resp.ok) {
        setSyncMessage('✅ Analysis queued! Refresh the page in ~30 seconds for updated insights.');
      } else {
        setSyncMessage('❌ Failed to trigger analysis. Please try again.');
      }
    } catch (e) {
      setSyncMessage('❌ Network error.');
    } finally {
      setIsSyncing(false);
      setTimeout(() => setSyncMessage(''), 6000);
    }
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 w-full">
      {/* Topic Trends & Gaps (Sarah Goal #4) */}
      <div className={`p-6 rounded-2xl relative group border transition-all duration-300 ${designMode === 'modern' ? 'bg-white border-slate-200 shadow-sm' : 'glass-panel border-white/10'}`}>
        <EnterpriseTooltip 
          title="AI Topic Intelligence" 
          enterpriseContext="Automatically surfaces recurring themes and 'hidden' knowledge gaps from thousands of conversations without manual tagging."
          customerContext="Ensures the assistant is always learning your specific needs and identifying where new information is required."
          position="top"
        >
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
            <div className="flex items-center gap-3">
              <div className={`w-10 h-10 rounded-xl ${designMode === 'modern' ? 'bg-blue-50 text-blue-600' : 'bg-blue-600/20 text-blue-400'} flex items-center justify-center`}>
                <TrendingUp size={20} />
              </div>
              <div>
                <h3 className={`text-xl font-bold ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>AI Topic Intelligence</h3>
                <p className={`text-xs ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>Automated clustering of knowledge gaps</p>
              </div>
            </div>
            {/* Phase 23: Refresh Analysis Button */}
            <EnterpriseTooltip
              title="Trigger Re-Analysis"
              enterpriseContext="Forces an immediate re-scan of all recent conversations. Useful after adding new knowledge base documents."
              customerContext="Updates the AI's understanding of your support patterns in real-time."
              position="left"
            >
              <button
                onClick={handleRefreshAnalysis}
                disabled={isSyncing}
                className={`flex items-center justify-center gap-1.5 text-sm font-bold text-white px-4 py-2 rounded-xl transition-all disabled:opacity-50 whitespace-nowrap
                  ${designMode === 'modern' ? 'bg-blue-600 hover:bg-blue-700 shadow-lg shadow-blue-600/20' : 'bg-blue-600 hover:bg-blue-500 shadow-lg shadow-blue-600/20'}`}
              >
                <RefreshCcw size={12} className={isSyncing ? 'animate-spin' : ''} />
                {isSyncing ? 'Syncing...' : 'Refresh'}
              </button>
            </EnterpriseTooltip>
          </div>
        </EnterpriseTooltip>

        {syncMessage && (
          <div className={`text-xs mb-4 px-3 py-2 rounded-lg ${syncMessage.includes('✅') ? 'bg-green-500/10 text-green-400' : 'bg-red-500/10 text-red-400'}`}>
            {syncMessage}
          </div>
        )}

        <div className="space-y-4">
          {/* AI Summary */}
          <EnterpriseTooltip 
            title="Automated Insight summary" 
            enterpriseContext="Condenses thousands of individual messages into actionable business summaries, saving hours of manual review."
            customerContext="Helps the team understand your needs faster to provide better, more tailored support."
            position="top"
          >
            <div className={`p-4 rounded-xl border transition-colors ${designMode === 'modern' ? 'bg-slate-50 border-slate-100' : 'bg-white/5 border-white/10'}`}>
              <h4 className={`text-sm font-bold mb-2 flex items-center gap-2 ${designMode === 'modern' ? 'text-blue-600' : 'text-blue-400'}`}>
                <CheckCircle size={14} /> Summary
              </h4>
              <p className={`text-sm leading-relaxed italic ${designMode === 'modern' ? 'text-slate-600' : 'text-slate-300'}`}>
                &ldquo;{latestTrend?.summary || "Analyzing historical patterns to identify support trends..."}&rdquo;
              </p>
            </div>
          </EnterpriseTooltip>

          {/* Phase 23: Top Issues Tags */}
          {topIssues.length > 0 && (
            <div className={`p-4 rounded-xl border transition-colors ${designMode === 'modern' ? 'bg-slate-50 border-slate-100' : 'bg-white/5 border-white/10'}`}>
              <h4 className={`text-sm font-bold mb-3 flex items-center gap-2 ${designMode === 'modern' ? 'text-cyan-600' : 'text-cyan-400'}`}>
                <Tag size={14} /> Recurring Issues ({topIssues.length})
              </h4>
              <div className="flex flex-wrap gap-2">
                {topIssues.map((issue, i) => (
                  <span
                    key={i}
                    className={`text-xs px-2 py-1 rounded-full border ${designMode === 'modern' ? 'bg-cyan-50 text-cyan-700 border-cyan-100' : 'bg-cyan-500/10 text-cyan-300 border-cyan-500/20'}`}
                  >
                    {issue}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Knowledge Gap Analysis */}
          <EnterpriseTooltip 
            title="Institutional Knowledge Gaps" 
            enterpriseContext="Proactively identifies where documented content is missing or failing to resolve user queries, guiding content strategy."
            customerContext="Alerts the company to update their records so you always get the most accurate answers."
            position="top"
          >
            <div className="p-4 rounded-xl bg-red-500/5 border border-red-500/10">
              <h4 className="text-sm font-bold text-red-400 mb-2 flex items-center gap-2">
                <AlertTriangle size={14} /> Knowledge Gap Analysis
              </h4>
              <div className="text-xs text-slate-400 leading-relaxed whitespace-pre-wrap">
                {latestTrend?.gap_analysis || "No critical knowledge gaps detected in recent 24h data."}
              </div>
              {/* Phase 23: Evidence Link — navigate to conversations view */}
              {latestTrend?.gap_analysis && (
                <a
                  href="/conversations"
                  className="mt-3 inline-flex items-center gap-1 text-xs text-red-400 hover:text-red-300 transition-colors font-semibold"
                >
                  View Evidence Transcripts <ArrowRight size={12} />
                </a>
              )}
            </div>
          </EnterpriseTooltip>
        </div>
        
        <div className="absolute top-2 right-4 text-[10px] text-slate-500 font-mono">
          Last Analysis: {latestTrend?.date || "N/A"}
        </div>
      </div>

      {/* Advanced Sentiment Breakdown (Sarah Goal #2) */}
      <div className={`p-6 rounded-2xl relative group border transition-all duration-300 ${designMode === 'modern' ? 'bg-white border-slate-200 shadow-sm' : 'glass-panel border-white/10'}`}>
        <EnterpriseTooltip 
          title="Sentiment Audit" 
          enterpriseContext="Goes beyond simple star ratings by using NLP to detect nuanced emotions like frustration or delight in real-time."
          customerContext="Ensures that even quiet customers are heard, allowing the business to address pain points before they escalate."
          position="top"
        >
          <div className="flex items-center gap-3 mb-6">
            <div className={`w-10 h-10 rounded-xl ${designMode === 'modern' ? 'bg-purple-50 text-purple-600' : 'bg-purple-600/20 text-purple-400'} flex items-center justify-center`}>
              <MessageSquare size={20} />
            </div>
            <div>
              <h3 className={`text-xl font-bold ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>Sentiment Audit</h3>
              <p className={`text-xs ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>Content-based satisfaction detection</p>
            </div>
            {/* Phase 23: Sentiment Health Indicator */}
            {totalSentiment > 0 && (
              <div className={`ml-auto text-sm font-bold flex items-center gap-1 ${healthColor}`}>
                <span>{healthIcon}</span>
                <span>{sentimentHealth === 'positive' ? 'Healthy' : sentimentHealth === 'negative' ? 'At Risk' : 'Balanced'}</span>
              </div>
            )}
          </div>
        </EnterpriseTooltip>

        <div className="space-y-6">
          {(['Satisfied', 'Neutral', 'Frustrated'] as const).map((label) => {
            const val = labelSentiment[label] || 0;
            const pct = getPercentage(val);
            const colorClass = 
              label === 'Satisfied' ? 'bg-green-500' : 
              label === 'Frustrated' ? 'bg-red-500' : 'bg-slate-500';
            
            return (
              <div key={label} className="space-y-2">
                <div className="flex justify-between items-end">
                  <span className={`text-sm font-semibold ${designMode === 'modern' ? 'text-slate-800' : 'text-white'}`}>{label}</span>
                  <span className={`text-xs font-bold ${designMode === 'modern' ? 'text-slate-400' : 'text-slate-500'}`}>{val.toLocaleString()} chats • {pct}%</span>
                </div>
                <div className={`h-2 w-full rounded-full overflow-hidden ${designMode === 'modern' ? 'bg-slate-100' : 'bg-white/5'}`}>
                  <div 
                    className={`h-full ${colorClass} transition-all duration-1000 ease-out`}
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </div>
            );
          })}
          
          <div className={`pt-4 mt-2 border-t ${designMode === 'modern' ? 'border-slate-100' : 'border-white/10'}`}>
             <div className={`${designMode === 'modern' ? 'bg-purple-50 text-slate-600' : 'bg-white/5 text-slate-400'} p-3 rounded-lg text-xs flex items-start gap-3`}>
                <div className="mt-0.5 text-purple-400">💡</div>
                <p>AI automatically analyzes every chat transcript to detect irritation or delight, providing deeper insight than stars alone.</p>
             </div>
          </div>
        </div>
      </div>
    </div>
  );
}
