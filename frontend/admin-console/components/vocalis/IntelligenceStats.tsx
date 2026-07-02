'use client';
import { TrendingUp, Users, Zap, ShieldCheck, Target, BarChart3, Clock, DollarSign } from 'lucide-react';

interface MetricProps {
  label: string;
  value: string | number;
  subValue?: string;
  trend?: string;
  icon: React.ReactNode;
  color: string;
  span?: string;
}

function StatCard({ label, value, subValue, trend, icon, color, span = "col-span-1" }: MetricProps) {
  return (
    <div className={`${span} glass-card rounded-3xl p-6 group`}>
      <div className="flex items-center justify-between mb-4">
        <div className={`p-3 rounded-2xl ${color} bg-opacity-10 transition-transform duration-500 group-hover:scale-110`}>
          {icon}
        </div>
        {trend && (
          <span className="text-[10px] font-black text-green-500 bg-green-500/10 px-2 py-0.5 rounded-full flex items-center gap-1">
            <TrendingUp size={10} /> {trend}
          </span>
        )}
      </div>
      <div className="space-y-1">
        <p className="text-[10px] font-black uppercase tracking-[0.2em] text-slate-500">{label}</p>
        <div className="flex items-baseline gap-2">
          <h4 className="text-3xl font-black text-white tracking-tight">{value}</h4>
          {subValue && <span className="text-xs font-bold text-slate-500">{subValue}</span>}
        </div>
      </div>
    </div>
  );
}

export default function IntelligenceStats({ metrics }: { metrics: any }) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 xl:grid-cols-6 gap-6">
      
      <StatCard 
        label="Volume Deflection"
        value={`${metrics?.deflection_rate || 0}%`}
        subValue="vs Human Support"
        trend="+14%"
        icon={<Zap className="text-yellow-400" size={20} />}
        color="bg-yellow-400"
      />

      <StatCard 
        label="Human Efficiency"
        value={`${metrics?.human_efficiency_score || 0}%`}
        subValue="Impact Multiplier"
        icon={<Users className="text-blue-400" size={20} />}
        color="bg-blue-400"
      />

      <StatCard 
        label="Intelligence Savings"
        value={`$${(metrics?.estimated_savings || 0).toFixed(3)}`}
        subValue="Semantic ROI"
        icon={<DollarSign className="text-emerald-400" size={20} />}
        color="bg-emerald-400"
      />

      <StatCard 
        label="Sentiment"
        value={`${(metrics?.avg_sentiment || 0).toFixed(1)}/5.0`}
        subValue="Average Rating"
        trend="+0.2"
        icon={<Target className="text-indigo-400" size={20} />}
        color="bg-indigo-400"
      />

      <StatCard 
        label="Groundedness"
        value={`${metrics?.groundedness_score || 0}%`}
        subValue="Trust Factor"
        icon={<ShieldCheck className="text-emerald-500" size={20} />}
        color="bg-emerald-500"
      />

      <StatCard 
        label="Total Bots"
        value={metrics?.total_bots || 0}
        subValue="Active Agents"
        icon={<BarChart3 className="text-slate-400" size={20} />}
        color="bg-slate-400"
      />

    </div>
  );
}
