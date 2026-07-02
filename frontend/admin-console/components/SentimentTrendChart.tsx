"use client";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
import { useToast } from "@/hooks/useToast";
import { useDesignSystem } from "../app/context/DesignSystemContext";

interface SentimentDataPoint {
  date: string;
  Satisfied: number;
  Neutral: number;
  Frustrated: number;
}

interface SentimentTrendChartProps {
  data: SentimentDataPoint[];
  loading?: boolean;
}

export default function SentimentTrendChart({ data, loading }: SentimentTrendChartProps) {
  const { designMode } = useDesignSystem();
  
  if (loading) {
    return (
      <div className="card-container col-span-4 h-[300px] flex items-center justify-center p-6">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  // Handle empty state
  if (!data || data.length === 0) {
    return (
      <Card className={`col-span-4 h-[300px] flex items-center justify-center ${designMode === 'modern' ? 'bg-slate-50 border-slate-200 border-dashed border-2' : 'bg-white/5 border-white/10 border-dashed border-2'}`}>
        <p className="text-slate-500 italic text-sm">No sentiment data available for this period.</p>
      </Card>
    );
  }

  return (
    <Card className={`${designMode === 'modern' ? 'bg-white border-slate-200 text-slate-900 shadow-sm' : 'bg-white/5 border-white/10 text-white'} overflow-hidden group`}>
      <CardHeader className="pb-2">
        <CardTitle className="text-xl font-bold">Sentiment Over Time</CardTitle>
        <CardDescription className={designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}>
          Daily volume of Satisfied, Neutral, and Frustrated conversations.
        </CardDescription>
      </CardHeader>
      <CardContent className="h-[300px]">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart
            data={data}
            margin={{ top: 10, right: 30, left: 0, bottom: 0 }}
          >
            <defs>
              <linearGradient id="colorSatisfied" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#10b981" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="colorNeutral" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#64748b" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#64748b" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="colorFrustrated" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={designMode === 'modern' ? 'rgba(0,0,0,0.05)' : 'rgba(255,255,255,0.05)'} />
            <XAxis
              dataKey="date"
              axisLine={false}
              tickLine={false}
              tick={{ fontSize: 10, fill: '#94a3b8' }}
              minTickGap={30}
            />
            <YAxis
              axisLine={false}
              tickLine={false}
              tick={{ fontSize: 10, fill: '#94a3b8' }}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: designMode === 'modern' ? "#ffffff" : "#1e293b",
                borderRadius: "12px",
                border: designMode === 'modern' ? "1px solid #e2e8f0" : "1px solid rgba(255,255,255,0.1)",
                boxShadow: "0 10px 15px -3px rgba(0, 0, 0, 0.1)",
                color: designMode === 'modern' ? "#1e293b" : "#f8fafc"
              }}
              itemStyle={{ fontSize: '12px', fontWeight: 'bold' }}
            />
            <Legend verticalAlign="top" height={36} iconType="circle" />
            <Area
              type="monotone"
              dataKey="Satisfied"
              stackId="1"
              stroke="#10b981"
              fillOpacity={1}
              fill="url(#colorSatisfied)"
              strokeWidth={2}
            />
            <Area
              type="monotone"
              dataKey="Neutral"
              stackId="1"
              stroke="#64748b"
              fillOpacity={1}
              fill="url(#colorNeutral)"
              strokeWidth={2}
            />
            <Area
              type="monotone"
              dataKey="Frustrated"
              stackId="1"
              stroke="#ef4444"
              fillOpacity={1}
              fill="url(#colorFrustrated)"
              strokeWidth={2}
            />
          </AreaChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}
