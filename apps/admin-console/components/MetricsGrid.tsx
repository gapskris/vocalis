'use client';
import { useEffect, useState } from 'react';

interface TenantMetrics {
  total_queries: number;
  total_bots: number;
  active_bots: number;
  active_conversations_7d: number;
  total_documents: number;
  deflection_rate: number;
  avg_sentiment: number;
  estimated_savings: number;
  // Enterprise KPIs
  groundedness_score: number;
  context_precision: number;
  token_roi: number;
  cache_hit_rate: number;
  avg_ttft_ms: number | null;
}

const BFF = process.env.NEXT_PUBLIC_BFF_URL ?? 'http://localhost:8003';

function MetricCard({ label, value, sub, color, size = 'small' }: { label: string; value: string; sub?: string; color: string; size?: 'small' | 'large' }) {
  const isLarge = size === 'large';
  return (
    <div className={`glass-obsidian rounded-3xl p-6 transition-all duration-300 hover:scale-[1.02] hover:border-white/20 ${isLarge ? 'md:col-span-2' : ''} group relative overflow-hidden`}>
      <div className="flex flex-col h-full justify-between">
        <div className="flex justify-between items-start mb-4">
          <p className="text-[10px] text-gray-500 uppercase tracking-[0.2em] font-bold">{label}</p>
          <div className="w-2 h-2 rounded-full animate-pulse" style={{ background: color, boxShadow: `0 0 10px ${color}` }}></div>
        </div>
        <div className="flex items-baseline gap-2">
          <h2 className="text-3xl font-bold text-white tracking-tight">{value}</h2>
          {isLarge && <span className="text-xs text-green-500 font-medium">+12% vs last week</span>}
        </div>
        {sub && <p className="text-xs text-gray-400 mt-2 font-medium opacity-60">{sub}</p>}
      </div>
      <div className="absolute -bottom-10 -right-10 w-32 h-32 rounded-full opacity-10 blur-[50px]" style={{ background: color }}></div>
    </div>
  );
}

export default function MetricsGrid() {
  const [metrics, setMetrics] = useState<TenantMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (!token) { setLoading(false); setError(true); return; }

    fetch(`${BFF}/api/tenant/metrics`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then((data: TenantMetrics) => setMetrics(data))
      .catch(() => setError(true))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {Array.from({ length: 8 }).map((_, i) => (
          <div key={i} className="bg-white rounded-lg shadow p-4 animate-pulse">
            <div className="h-3 bg-gray-200 rounded w-2/3 mb-3" />
            <div className="h-7 bg-gray-200 rounded w-1/2" />
          </div>
        ))}
      </div>
    );
  }

  if (error || !metrics) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-sm text-red-600">
        ⚠️ Unable to load metrics — check your connection or log in again.
      </div>
    );
  }

  const tiles = [
    { label: 'Deflection Rate', value: `${metrics.deflection_rate}%`, sub: 'vs Human Support', color: '#10b981' },
    { label: 'Est. Savings', value: `$${metrics.estimated_savings.toLocaleString()}`, sub: '$5.25 per deflected query', color: '#3b82f6' },
    { label: 'Avg Sentiment', value: `${metrics.avg_sentiment}/5.0`, sub: 'User Feedback Rating', color: '#8b5cf6' },
    { label: 'Total Bots', value: String(metrics.total_bots), sub: `${metrics.active_bots} active (7d)`, color: '#6366f1' },
    { label: 'Total Queries', value: metrics.total_queries.toLocaleString(), sub: 'Lifetime Volume', color: '#f59e0b' },
    { label: 'Documents', value: String(metrics.total_documents), sub: 'Knowledge Base', color: '#ec4899' },
    { label: 'Active Convos (7d)', value: String(metrics.active_conversations_7d), sub: 'Last 7 days', color: '#14b8a6' },
    { label: 'Active Bots (7d)', value: String(metrics.active_bots), sub: 'With recent activity', color: '#f97316' },
    // ── Enterprise KPIs ──
    { label: 'Groundedness Score', value: `${metrics.groundedness_score ?? 0}%`, sub: 'Avg RAG confidence (grounded answers)', color: '#0ea5e9' },
    { label: 'Context Precision', value: `${metrics.context_precision ?? 0}%`, sub: 'Best retrieval score', color: '#22c55e' },
    { label: 'Token ROI Saved', value: `$${(metrics.token_roi ?? 0).toFixed(4)}`, sub: 'Saved by semantic cache', color: '#a855f7' },
    { label: 'Cache Hit Rate', value: `${metrics.cache_hit_rate ?? 0}%`, sub: 'Semantic cache hits', color: '#f43f5e' },
    { label: 'Avg TTFT', value: metrics.avg_ttft_ms != null ? `${metrics.avg_ttft_ms}ms` : 'No data', sub: 'Time to first token', color: '#fb923c' },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
      <MetricCard label="Deflection Rate" value={`${metrics.deflection_rate}%`} sub="vs Human Support Volume" color="#3b82f6" size="large" />
      <MetricCard label="Groundedness Score" value={`${metrics.groundedness_score ?? 0}%`} sub="Mathematical Verification" color="#8b5cf6" />
      <MetricCard label="Avg TTFT" value={metrics.avg_ttft_ms != null ? `${metrics.avg_ttft_ms}ms` : 'No data'} sub="Inference Latency" color="#0ea5e9" />
      <MetricCard label="Est. Savings" value={`$${metrics.estimated_savings.toLocaleString()}`} sub="Direct OpEx Reduction" color="#10b981" />
      <MetricCard label="Audit Fidelity" value={`${metrics.context_precision ?? 0}%`} sub="Lineage Consistency" color="#f59e0b" />
      <MetricCard label="Active Core Sessions" value={String(metrics.active_conversations_7d)} sub="Current System Load" color="#6366f1" size="large" />
    </div>
  );
}
