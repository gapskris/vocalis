'use client';
import { useEffect, useState } from 'react';
import { useDesignSystem } from '../../app/context/DesignSystemContext';
import { TrendingUp, BarChart3, Star, AlertCircle, CheckCircle2, Search, Calendar } from 'lucide-react';

interface FeedbackTrendData {
  period_days: number;
  feedback_count: number;
  average_rating: number;
  average_quality_score: number;
  ratings_distribution: Record<string, number>;
  most_common_issues: Array<{ issue: string; count: number }>;
  improvement_areas: string[];
}

interface FeedbackTrendsProps {
  token: string;
}

export default function FeedbackTrends({ token }: FeedbackTrendsProps) {
  const { designMode } = useDesignSystem();
  const [trends, setTrends] = useState<FeedbackTrendData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [days, setDays] = useState(30);

  useEffect(() => {
    fetchTrends();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [days]);

  const fetchTrends = async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await fetch(
        `http://localhost:8003/super-admin/feedback-trends?days=${days}`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error(`Failed to fetch trends: ${response.statusText}`);
      }

      const data = await response.json();
      setTrends(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load trends');
      console.error('Error fetching trends:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <div className="py-24 text-center text-body-muted animate-pulse font-bold tracking-widest uppercase text-xs">Processing global feedback tokens...</div>;
  }

  if (error) {
    return <div className="py-24 text-center text-red-500 font-bold border border-red-500/20 rounded-2xl bg-red-500/5">{error}</div>;
  }

  if (!trends) {
    return <div className="py-24 text-center text-body-muted">No feedback trends available</div>;
  }

  const maxCount = Math.max(...trends.most_common_issues.map((i) => i.count), 1);
  const ratingsArray = [1, 2, 3, 4, 5];
  const maxRating = Math.max(...ratingsArray.map((r) => trends.ratings_distribution[r.toString()] || 0), 1);

  return (
    <div className="space-y-6">
      {/* Period Selector */}
      <div className="card-container p-4 flex items-center gap-2 justify-center md:justify-start overflow-x-auto no-scrollbar">
        <span className="text-label-caps text-slate-500 mr-2 whitespace-nowrap"><Calendar size={14} className="inline mr-1" /> Horizon:</span>
        {[7, 30, 90].map((period) => (
          <button
            key={period}
            onClick={() => setDays(period)}
            className={`px-4 py-2 rounded-xl text-xs font-black transition-all border whitespace-nowrap
              ${days === period 
                ? 'bg-blue-600 border-blue-600 text-white shadow-lg shadow-blue-500/20' 
                : (designMode === 'modern' 
                    ? 'bg-white border-slate-200 text-slate-600 hover:border-slate-300' 
                    : 'bg-slate-900 border-white/10 text-slate-400 hover:text-white hover:border-white/20')}`}
          >
            Last {period} Days
          </button>
        ))}
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Key Metrics */}
        <div className="card-container p-6">
          <h3 className="text-header-sub mb-6 flex items-center gap-2">
            <TrendingUp size={18} className="text-blue-500" /> Platform Sentiment
          </h3>
          <div className="grid grid-cols-2 gap-4">
            {[
              { label: 'Signal Count', value: trends.feedback_count, icon: '📡' },
              { label: 'Avg Rating', value: `${trends.average_rating.toFixed(2)}/5`, icon: '⭐' },
              { label: 'Quality Score', value: `${(trends.average_quality_score * 100).toFixed(1)}%`, icon: '🎯' },
              { label: 'Trend Scope', value: `${trends.period_days}d`, icon: '🕒' }
            ].map((metric) => (
              <div key={metric.label} className={`p-4 rounded-2xl border ${designMode === 'modern' ? 'bg-slate-50 border-slate-100' : 'bg-slate-950/30 border-white/5'}`}>
                <div className="text-xl mb-1">{metric.icon}</div>
                <div className={`text-lg font-black ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>{metric.value}</div>
                <div className="text-label-caps text-slate-500 mt-0.5">{metric.label}</div>
              </div>
            ))}
          </div>
        </div>

        {/* Ratings Distribution */}
        <div className="card-container p-6">
          <h3 className="text-header-sub mb-6 flex items-center gap-2">
            <Star size={18} className="text-amber-500" /> Ratings Cloud
          </h3>
          <div className="space-y-3">
            {ratingsArray.reverse().map((rating) => {
              const count = trends.ratings_distribution[rating.toString()] || 0;
              return (
                <div key={rating} className="flex flex-col gap-1">
                  <div className="flex justify-between items-center text-[10px] font-black uppercase tracking-widest px-1">
                    <span className={designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}>{rating}★ Cluster</span>
                    <span className="text-blue-500">{count} units</span>
                  </div>
                  <div className={`h-2 rounded-full overflow-hidden ${designMode === 'modern' ? 'bg-slate-100' : 'bg-slate-950'}`}>
                    <div
                      className={`h-full rounded-full transition-all duration-1000 ${
                        rating >= 4 ? 'bg-emerald-500' : 
                        rating >= 3 ? 'bg-amber-500' : 
                        'bg-red-500'
                      }`}
                      style={{ width: `${(count / maxRating) * 100}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Most Common Issues */}
        <div className="card-container p-6">
          <h3 className="text-header-sub mb-6 flex items-center gap-2">
            <AlertCircle size={18} className="text-red-500" /> Friction Signals
          </h3>
          <div className="space-y-4">
            {trends.most_common_issues.length === 0 ? (
              <p className="text-body-muted py-8 text-center italic">No negative interference detected</p>
            ) : (
              trends.most_common_issues.map((issue) => (
                <div key={issue.issue} className="flex flex-col gap-1.5">
                  <div className="flex justify-between items-center text-xs font-bold px-1">
                    <span className={designMode === 'modern' ? 'text-slate-700' : 'text-slate-200'}>{issue.issue}</span>
                    <span className="text-slate-500">{issue.count} cases</span>
                  </div>
                  <div className={`h-2.5 rounded-full overflow-hidden ${designMode === 'modern' ? 'bg-slate-100' : 'bg-slate-950'}`}>
                    <div
                      className="h-full bg-blue-600 rounded-full transition-all duration-1000"
                      style={{ width: `${(issue.count / maxCount) * 100}%` }}
                    />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Improvement Areas */}
        <div className="card-container p-6">
          <h3 className="text-header-sub mb-6 flex items-center gap-2">
            <CheckCircle2 size={18} className="text-emerald-500" /> Network Optimization
          </h3>
          {trends.improvement_areas.length === 0 ? (
            <p className="text-body-muted py-8 text-center italic">Platform already operating at peak baseline</p>
          ) : (
            <div className="grid grid-cols-1 gap-3">
              {trends.improvement_areas.map((area) => (
                <div key={area} className={`p-3 rounded-xl border flex items-center gap-3 ${designMode === 'modern' ? 'bg-emerald-50 border-emerald-100 text-emerald-900 font-medium' : 'bg-emerald-500/5 border-emerald-500/10 text-emerald-200'}`}>
                  <div className={`w-6 h-6 rounded-lg flex items-center justify-center ${designMode === 'modern' ? 'bg-white' : 'bg-emerald-500/20'}`}>
                     <TrendingUp size={12} className="text-emerald-500" />
                  </div>
                  <span className="text-xs uppercase font-bold tracking-wider">
                    {area}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
