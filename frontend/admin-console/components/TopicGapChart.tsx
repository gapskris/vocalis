"use client";

import React, { useMemo } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell
} from 'recharts';
import { Card, CardHeader, CardTitle, CardContent, CardDescription } from "@/components/ui/card";
import { useDesignSystem } from "../app/context/DesignSystemContext";

interface TenantTrend {
  id: number;
  date: string;
  summary: string;
  top_issues: string[];
  gap_analysis: string;
  created_at: string;
}

interface TopicGapChartProps {
  data: TenantTrend[];
  loading?: boolean;
  title?: string;
}

export default function TopicGapChart({ data, loading, title = "Recurring Knowledge Gaps" }: TopicGapChartProps) {
  const { designMode } = useDesignSystem();
  const aggregatedData = useMemo(() => {
    console.log('[DEBUG][TopicGapChart] Input Data:', data);
    if (!data || data.length === 0) return [];

    const counts: Record<string, { topic: string; frequency: number; gap_score: number }> = {};
    
    // Process all trends to find recurring issues
    data.forEach((trend, index) => {
      const issues = trend.top_issues || [];
      // Recency weight: recent trends contribute more to the "gap score"
      const weight = (index + 1) / data.length; 
      
      issues.forEach(issue => {
        if (!counts[issue]) {
          counts[issue] = { topic: issue, frequency: 0, gap_score: 0 };
        }
        counts[issue].frequency += 1;
        counts[issue].gap_score += weight;
      });
    });

    // Normalize gap score to 0-1 and sort
    const result = Object.values(counts)
      .map(item => ({
        ...item,
        gap_score: Math.min(item.gap_score / 3, 1) // Scaled so appearing 3 times is "high priority"
      }))
      .sort((a, b) => b.gap_score - a.gap_score)
      .slice(0, 10);

    console.log('[DEBUG][TopicGapChart] Aggregated Result:', result);
    return result;
  }, [data]);

  const getColor = (score: number) => {
    if (score > 0.6) return "#ef4444"; // Red for high consistency gap
    if (score > 0.3) return "#f59e0b"; // Orange for emerging gap
    return "#3b82f6"; // Blue for informational
  };

  if (loading) {
    return (
      <Card className={`w-full h-[300px] flex items-center justify-center ${designMode === 'modern' ? 'bg-slate-50 border-slate-100' : 'bg-white/5 border-white/10'}`}>
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
      </Card>
    );
  }

  if (aggregatedData.length === 0) {
    return (
      <Card className={`w-full h-[300px] flex items-center justify-center border-dashed border-2 ${designMode === 'modern' ? 'bg-slate-50 border-slate-200' : 'bg-white/5 border-white/10'}`}>
        <p className="text-slate-500 italic text-sm">No trend issues identified yet.</p>
      </Card>
    );
  }

  return (
    <Card className={`w-full h-full min-h-[400px] flex flex-col ${designMode === 'modern' ? 'bg-white border-slate-200 text-slate-900 shadow-sm' : 'bg-white/5 border-white/10 text-white'} overflow-hidden group`}>
      <CardHeader className="pb-2">
        <CardTitle className={`text-xl font-bold ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>{title}</CardTitle>
        <CardDescription className={designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}>
          Recurring issues flagged across historical support analysis.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex-1 pt-4">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={aggregatedData}
            layout="vertical"
            margin={{ top: 5, right: 30, left: 0, bottom: 5 }}
          >
            <CartesianGrid strokeDasharray="3 3" horizontal={true} vertical={false} stroke={designMode === 'modern' ? 'rgba(0,0,0,0.05)' : 'rgba(255,255,255,0.05)'} />
            <XAxis type="number" domain={[0, 1]} hide />
            <YAxis 
              dataKey="topic" 
              type="category" 
              width={140} 
              fontSize={10}
              tickLine={false}
              axisLine={false}
              tick={{ fill: '#94a3b8' }}
            />
            <Tooltip 
              cursor={{ fill: designMode === 'modern' ? 'rgba(0,0,0,0.02)' : 'rgba(255,255,255,0.05)' }}
              formatter={(value: number) => `${Math.round(value * 100)}%`}
              contentStyle={{ 
                backgroundColor: designMode === 'modern' ? "#ffffff" : "#1e293b", 
                borderRadius: '12px', 
                border: designMode === 'modern' ? '1px solid #e2e8f0' : '1px solid rgba(255,255,255,0.1)', 
                boxShadow: designMode === 'modern' ? '0 10px 15px -3px rgba(0, 0, 0, 0.05)' : '0 10px 15px -3px rgba(0, 0, 0, 0.3)',
                color: designMode === 'modern' ? '#1e293b' : '#f8fafc' 
              }}
              itemStyle={{ fontSize: '12px', fontWeight: 'bold' }}
            />
            <Bar 
              dataKey="gap_score" 
              name="Priority Score"
              radius={[0, 4, 4, 0]}
              barSize={16}
            >
              {aggregatedData.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={getColor(entry.gap_score)} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}
