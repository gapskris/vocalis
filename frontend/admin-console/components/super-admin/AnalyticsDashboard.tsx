import { useEffect, useState } from 'react';
import { useDesignSystem } from '../../app/context/DesignSystemContext';
import CreditChart from '../CreditChart';
import MetricsGrid from '../MetricsGrid';
import TrendAnalysis from '../TrendAnalysis';
import SentimentTrendChart from '../SentimentTrendChart';
import WordCloud from '../WordCloud';
import TopicGapChart from '../TopicGapChart';
import { AlertTriangle, RefreshCcw, LayoutDashboard, TrendingUp, Sparkles, MessageSquare, Tag, ArrowRight } from 'lucide-react';

interface Analytics {
  total_users: number;
  unique_users: number;
  total_tenants: number;
  total_bots: number;
  active_bots: number;
  total_queries: number;
  total_conversations: number;
  active_conversations_7d: number;
  total_messages: number;
  total_documents: number;
  total_feedback: number;
  total_user_feedback: number;
  average_feedback_rating: number;
  average_user_feedback_rating: number;
  avg_sentiment: number;
  top_issues: Array<{ issue: string; count: number }>;
  // New Enterprise KPIs
  deflection_rate: number;
  groundedness_score: number;
  context_precision: number;
  answer_relevance: number;
  token_roi: number;
  cache_hit_rate: number;
  avg_ttft_ms: number;
  knowledge_reliability: number;
  conversational_depth: number;
  failed_queries: Array<{ content: string; count: number }>;
  active_tenants_7d: number;
  total_actual_llm_cost: number;
  estimated_savings: number;
  platform_roi_ratio: number;
  sentiment_distribution: Record<string, number>;
  human_efficiency_score: number;
  top_knowledge_gaps: Array<{ content: string; count: number }>;
}

interface AnalyticsDashboardProps {
  token: string;
}

export default function AnalyticsDashboard({ token }: AnalyticsDashboardProps) {
  const { designMode } = useDesignSystem();
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [costData, setCostData] = useState<any[]>([]);
  const [sentimentTrend, setSentimentTrend] = useState<any[]>([]);
  const [topicTrends, setTopicTrends] = useState<any[]>([]);
  const [latestTrend, setLatestTrend] = useState<any>(null);
  const [userQueriesText, setUserQueriesText] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [loadingCharts, setLoadingCharts] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchAnalytics();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const fetchAnalytics = async () => {
    try {
      setLoading(true);
      setError(null);
      const [analyticsData, failedQueriesData, costDataRes] = await Promise.all([
        fetch('/api/proxy/api/super-admin/platform-metrics', {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch('/api/proxy/api/super-admin/analytics/failed-queries', {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch('/api/proxy/api/super-admin/analytics/cost-per-bot', {
          headers: { Authorization: `Bearer ${token}` },
        })
      ]);

      if (!analyticsData.ok || !failedQueriesData.ok || !costDataRes.ok) {
        throw new Error(`Failed to fetch platform metrics`);
      }

      const analyticsRes = await analyticsData.json();
      const failedQueries = await failedQueriesData.json();
      const costJson = await costDataRes.json();
      
      setCostData(costJson);
      setAnalytics({
        ...analyticsRes,
        failed_queries: failedQueries
      } as Analytics);

      // Now fetch the additional chart data (Superset of tenant view)
      setLoadingCharts(true);
      const [sentimentRes, topicRes, queriesRes, latestTrendRes] = await Promise.all([
        fetch('/api/proxy/api/super-admin/analytics/sentiment-trend', {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch('/api/proxy/api/super-admin/analytics/topic-trends', {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch('/api/proxy/api/super-admin/analytics/raw-user-queries', {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch('/api/proxy/api/super-admin/analytics/latest-trend', {
          headers: { Authorization: `Bearer ${token}` },
        })
      ]);

      if (sentimentRes.ok) setSentimentTrend(await sentimentRes.json());
      if (topicRes.ok) setTopicTrends(await topicRes.json());
      if (latestTrendRes.ok) setLatestTrend(await latestTrendRes.json());
      if (queriesRes.ok) {
        const queriesData = await queriesRes.json();
        setUserQueriesText(queriesData.text || "");
      }

    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load analytics');
      console.error('Error fetching analytics:', err);
    } finally {
      setLoading(false);
      setLoadingCharts(false);
    }
  };

  if (loading) {
    return <div className="py-24 text-center text-body-muted animate-pulse">Scanning platform metrics...</div>;
  }

  if (error) {
    return <div className="py-24 text-center text-red-500 font-bold border border-red-500/20 rounded-2xl bg-red-500/5">{error}</div>;
  }

  if (!analytics) {
    return <div className="py-24 text-center text-body-muted">No analytics data available</div>;
  }

  const maxIssueCount = Math.max(...analytics.top_issues.map((i) => i.count), 1);

  const metrics = [
    { label: 'Total Users', value: analytics.total_users, icon: '👥', color: 'text-blue-500' },
    { label: 'Tenants', value: analytics.total_tenants, icon: '🏢', color: 'text-emerald-500' },
    { label: 'Bots', value: analytics.total_bots, icon: '🤖', color: 'text-purple-500' },
    { label: 'Deflection', value: `${analytics.deflection_rate}%`, icon: '🎯', color: 'text-emerald-400' },
    { label: 'Groundedness', value: `${analytics.groundedness_score}%`, icon: '🛡️', color: 'text-blue-400' },
    { label: 'Token ROI', value: `$${analytics.token_roi.toFixed(3)}`, icon: '💸', color: 'text-rose-500' },
    { label: 'Latency', value: `${analytics.avg_ttft_ms}ms`, icon: '⚡', color: 'text-amber-500' },
    { label: 'Reliability', value: `${analytics.knowledge_reliability}%`, icon: '📁', color: 'text-indigo-500' },
    { label: 'Active Tenants', value: analytics.active_tenants_7d, icon: '📈', color: 'text-cyan-500' },
    { label: 'Value Multiplier', value: `${analytics.platform_roi_ratio}x`, icon: '💎', color: 'text-teal-500' },
  ];

  return (
    <div className="space-y-6">
      {/* Key Metrics Grid - The Superset */}
      <MetricsGrid
        activeBots={analytics.active_bots}
        activeAssistants={analytics.total_bots}
        totalQueries={analytics.total_queries}
        activeConversations7d={analytics.active_conversations_7d}
        totalDocuments={analytics.total_documents}
        totalConversations={analytics.total_conversations}
        deflectionRate={analytics.deflection_rate}
        estimatedSavings={analytics.estimated_savings}
        avgSentiment={analytics.avg_sentiment}
        uniqueUsers={analytics.unique_users}
        knowledgeReliability={analytics.knowledge_reliability}
        conversationalDepth={analytics.conversational_depth}
        groundednessScore={analytics.groundedness_score}
        contextPrecision={analytics.context_precision}
        answerRelevance={analytics.answer_relevance}
        tokenRoi={analytics.token_roi}
        cacheHitRate={analytics.cache_hit_rate}
        avgTtftMs={analytics.avg_ttft_ms}
        roiRatio={analytics.platform_roi_ratio}
        humanEfficiencyScore={analytics.human_efficiency_score}
        topKnowledgeGaps={analytics.top_knowledge_gaps}
        isSuperAdmin={true}
        isStealthMode={false}
      />

      {/* Charts / Details */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <TrendAnalysis
            latestTrend={latestTrend} 
            labelSentiment={analytics.sentiment_distribution}
          />
        </div>
        <SentimentTrendChart data={sentimentTrend} loading={loadingCharts} />
      </div>

      {/* Platform Cost Attribution (Sarah Chen Goal #4) - Moved higher for visibility */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <CreditChart data={costData} loading={loading} />
        </div>
        <div className="card-container p-6">
          <h3 className="text-header-sub mb-6 flex items-center gap-2">
            <span className="text-green-500">$</span> Spend Breakdown
          </h3>
          <div className="space-y-4 max-h-[400px] overflow-y-auto pr-2 custom-scrollbar">
            {costData.length === 0 ? (
              <p className="text-body-muted py-8 text-center italic">No platform-wide usage recorded</p>
            ) : (
              costData.map((item, i) => {
                const maxCost = Math.max(...costData.map((d: any) => d.total_spend), 0.01);
                const pct = (item.total_spend / maxCost) * 100;
                return (
                  <div key={i} className="flex flex-col gap-1.5">
                    <div className="flex justify-between items-center text-xs font-bold px-1">
                      <span className={`truncate max-w-[150px] ${designMode === 'modern' ? 'text-slate-700' : 'text-slate-200'}`} title={item.bot_name}>
                        {item.bot_name}
                      </span>
                      <span className="text-slate-500">${item.total_spend.toFixed(2)}</span>
                    </div>
                    <div className={`h-2 rounded-full overflow-hidden ${designMode === 'modern' ? 'bg-slate-100' : 'bg-slate-950'}`}>
                      <div
                        className="h-full bg-emerald-500 rounded-full transition-all duration-1000"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                    <div className="flex justify-between text-[9px] text-slate-500 px-1 italic">
                      <span>{item.query_count} queries</span>
                      <span>ROI: {item.roi_ratio}x</span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
          <p className="text-[10px] text-slate-500 italic mt-6 border-t border-white/5 pt-4">
            Financial transparency across all integrated platform assistants.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-1 h-full flex flex-col">
          <TopicGapChart data={topicTrends} loading={loadingCharts} />
        </div>
        <div className="lg:col-span-1 h-full flex flex-col">
          <WordCloud text={userQueriesText} />
        </div>
        
        {/* Top Issues (Migrated from original AnalyticsDashboard) */}
        <div className="card-container p-6 lg:col-span-1">
          <h3 className="text-header-sub mb-6 flex items-center gap-2">
            <span className="text-rose-500">🔴</span> Top Issues Report
          </h3>
          <div className="space-y-4">
            {analytics.top_issues.length === 0 ? (
              <p className="text-body-muted py-8 text-center italic">No business process friction detected</p>
            ) : (
              analytics.top_issues.map((issue) => (
                <div key={issue.issue} className="flex flex-col gap-1.5">
                  <div className="flex justify-between items-center text-xs font-bold px-1">
                    <span className={designMode === 'modern' ? 'text-slate-700' : 'text-slate-200'}>{issue.issue}</span>
                    <span className="text-slate-500">{issue.count} cases</span>
                  </div>
                  <div className={`h-2.5 rounded-full overflow-hidden ${designMode === 'modern' ? 'bg-slate-100' : 'bg-slate-950'}`}>
                    <div
                      className="h-full bg-blue-600 rounded-full transition-all duration-1000"
                      style={{ width: `${(issue.count / maxIssueCount) * 100}%` }}
                    />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Platform Knowledge Gaps (Stealth Mode Item) */}
      <div className={`p-6 rounded-2xl border transition-all relative overflow-hidden group ${designMode === 'modern' ? 'bg-white border-slate-300 shadow-sm' : 'glass-panel border-rose-500/30 bg-rose-500/5'}`}>
        <div className="absolute inset-0 bg-gradient-to-br from-rose-500/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-700 pointer-events-none" />
        
        <div className="flex items-center gap-3 mb-4 relative z-10">
          <div className={`w-12 h-12 rounded-2xl flex items-center justify-center text-xl shadow-lg ${designMode === 'modern' ? 'bg-rose-50 text-rose-500 shadow-rose-500/10' : 'bg-rose-500/20 text-rose-400 shadow-rose-500/20'}`}>
            <AlertTriangle size={24} className="animate-pulse" />
          </div>
          <div>
            <h3 className={`text-xl font-black tracking-tight ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>
              Platform Knowledge Gaps
            </h3>
            <p className="text-[10px] text-rose-500/70 font-bold uppercase tracking-widest">Global Failed Queries</p>
          </div>
        </div>
        
        <p className="text-xs text-slate-500 mb-6 relative z-10">
          Raw user queries that received low-confidence responses across all tenants. 
          Use this to identify missing documentation or training needs platform-wide.
        </p>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {analytics.failed_queries.length === 0 ? (
            <p className="col-span-full text-center py-8 text-body-muted italic">No major knowledge gaps identified</p>
          ) : (
            analytics.failed_queries.map((q, i) => (
              <div key={i} className={`p-4 rounded-xl border flex justify-between items-center ${designMode === 'modern' ? 'bg-white border-slate-200' : 'bg-slate-900 border-white/10'}`}>
                <span className="text-sm font-medium truncate pr-4" title={q.content}>{q.content}</span>
                <span className="bg-rose-500/20 text-rose-500 text-[10px] font-black px-2 py-0.5 rounded-full">{q.count}x</span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
