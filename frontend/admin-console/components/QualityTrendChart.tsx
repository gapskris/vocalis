'use client';
import React, { useState, useEffect } from 'react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';
import { Target, Info, Sparkles } from 'lucide-react';
import { useDesignSystem } from '../app/context/DesignSystemContext';

interface QualityData {
  date: string;
  groundedness: number;
  relevance: number;
  sample_size: number;
}

export default function QualityTrendChart({ botId }: { botId?: number | null }) {
  const [data, setData] = useState<QualityData[]>([]);
  const [loading, setLoading] = useState(true);
  const { theme } = useDesignSystem();

  useEffect(() => {
    fetchQualityTrends();
  }, [botId]);

  const fetchQualityTrends = async () => {
    setLoading(true);
    try {
      const url = botId 
        ? `/api/superadmin/analytics/quality-trends?bot_id=${botId}` 
        : `/api/superadmin/analytics/quality-trends`;
      const resp = await fetch(url);
      if (resp.ok) {
        setData(await resp.json());
      }
    } catch (err) {
      console.error("Failed to fetch quality trends:", err);
    } finally {
      setLoading(false);
    }
  };

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <div className={`p-4 rounded-xl border shadow-2xl backdrop-blur-md ${theme === 'dark' ? 'bg-slate-900/90 border-white/10 text-white' : 'bg-white/90 border-slate-200 text-slate-900'}`}>
          <p className="text-xs font-black uppercase tracking-widest mb-2 opacity-60">{label}</p>
          <div className="space-y-1.5">
            {payload.map((entry: any, index: number) => (
              <div key={index} className="flex items-center justify-between gap-6">
                <span className="flex items-center gap-2 text-xs font-bold">
                  <div className="w-2 h-2 rounded-full" style={{ backgroundColor: entry.color }} />
                  {entry.name}:
                </span>
                <span className="text-sm font-black">{(entry.value * 100).toFixed(0)}%</span>
              </div>
            ))}
            <div className="pt-2 mt-2 border-t border-white/5 flex items-center justify-between gap-6">
               <span className="text-[10px] uppercase font-bold text-slate-500">Sample Size</span>
               <span className="text-xs font-bold">{payload[0].payload.sample_size} turns</span>
            </div>
          </div>
        </div>
      );
    }
    return null;
  };

  if (loading && data.length === 0) {
    return (
      <div className="h-[350px] w-full flex items-center justify-center animate-pulse bg-slate-500/5 rounded-2xl border border-dashed border-slate-500/20">
        <div className="flex flex-col items-center gap-2">
          <Target className="text-slate-400 animate-spin-slow" size={24} />
          <p className="text-[10px] uppercase tracking-[0.2em] font-black text-slate-500">Analyzing Precision Metrics...</p>
        </div>
      </div>
    );
  }

  return (
    <div className={`rounded-2xl border p-6 transition-all duration-300 ${theme === 'dark' ? 'bg-slate-900/40 border-white/5' : 'bg-white border-slate-200 shadow-sm'}`}>
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-3">
          <div className={`w-10 h-10 rounded-xl flex items-center justify-center border ${theme === 'dark' ? 'bg-blue-500/10 border-blue-500/20 text-blue-400' : 'bg-blue-50 border-blue-100 text-blue-600'}`}>
            <Target size={20} />
          </div>
          <div>
            <h3 className={`text-lg font-bold leading-tight ${theme === 'dark' ? 'text-white' : 'text-slate-900'}`}>
              Quality Intelligence Trends
            </h3>
            <p className="text-xs text-slate-500 font-medium">Monitoring Groundedness & Relevance vs Baseline</p>
          </div>
        </div>
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-500 text-[10px] font-black uppercase tracking-widest">
           <Sparkles size={12} className="animate-pulse" /> Live Eval
        </div>
      </div>

      <div className="h-[250px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={theme === 'dark' ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.05)'} />
            <XAxis 
              dataKey="date" 
              axisLine={false} 
              tickLine={false} 
              tick={{ fontSize: 10, fontWeight: 700, fill: '#64748b' }} 
              dy={10}
            />
            <YAxis 
              domain={[0, 1]} 
              axisLine={false} 
              tickLine={false} 
              tick={{ fontSize: 10, fontWeight: 700, fill: '#64748b' }} 
              tickFormatter={(val) => `${(val * 100).toFixed(0)}%`}
            />
            <Tooltip content={<CustomTooltip />} />
            <Line 
              type="monotone" 
              dataKey="groundedness" 
              name="Groundedness" 
              stroke="#10b981" 
              strokeWidth={4} 
              dot={{ r: 4, fill: '#10b981', strokeWidth: 2, stroke: theme === 'dark' ? '#0f172a' : '#fff' }}
              activeDot={{ r: 8, strokeWidth: 0 }} 
            />
            <Line 
              type="monotone" 
              dataKey="relevance" 
              name="Relevance" 
              stroke="#3b82f6" 
              strokeWidth={4} 
              dot={{ r: 4, fill: '#3b82f6', strokeWidth: 2, stroke: theme === 'dark' ? '#0f172a' : '#fff' }}
              activeDot={{ r: 8, strokeWidth: 0 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className={`mt-6 p-4 rounded-xl flex items-start gap-3 border ${theme === 'dark' ? 'bg-black/20 border-white/5' : 'bg-slate-50 border-slate-200'}`}>
        <Info className="text-blue-500 shrink-0" size={16} />
        <p className="text-[11px] leading-relaxed text-slate-500 font-medium italic">
          <strong>Institutional Standard:</strong> Scores below 0.85 (85%) trigger automated "Groundedness Alerts" and may require manual knowledge base fine-tuning.
        </p>
      </div>
    </div>
  );
}
