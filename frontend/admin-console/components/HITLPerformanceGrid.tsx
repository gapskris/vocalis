'use client';
import React, { useState, useEffect } from 'react';
import { Shield, CheckCircle, XCircle, Clock, Zap } from 'lucide-react';
import { useDesignSystem } from '../app/context/DesignSystemContext';

interface HITLStats {
  approved?: number;
  rejected?: number;
  pending?: number;
  avg_latency_sec?: number;
}

export default function HITLPerformanceGrid() {
  const [stats, setStats] = useState<HITLStats>({});
  const [loading, setLoading] = useState(true);
  const { theme } = useDesignSystem();

  useEffect(() => {
    fetchStats();
    const interval = setInterval(fetchStats, 30000); // Polling for ops dashboard
    return () => clearInterval(interval);
  }, []);

  const fetchStats = async () => {
    try {
      const resp = await fetch('/api/superadmin/analytics/hitl-stats');
      if (resp.ok) {
        setStats(await resp.json());
      }
    } catch (err) {
      console.error("Failed to fetch HITL stats:", err);
    } finally {
      setLoading(false);
    }
  };

  const totalActions = (stats.approved || 0) + (stats.rejected || 0) + (stats.pending || 0);
  const approvalRate = totalActions > 0 ? (((stats.approved || 0) / (totalActions - (stats.pending || 0))) * 100).toFixed(0) : "0";

  const MetricCard = ({ title, value, subfix, icon: Icon, color, secondary }: any) => (
    <div className="glass-obsidian p-6 rounded-3xl border border-white/5 hover:border-white/10 transition-all duration-500 group relative overflow-hidden">
      {/* Subtle Background Glow */}
      <div className={`absolute -bottom-10 -right-10 w-32 h-32 opacity-10 blur-3xl pointer-events-none transition-opacity group-hover:opacity-20 ${color.includes('emerald') ? 'bg-emerald-500' : color.includes('red') ? 'bg-red-500' : color.includes('orange') ? 'bg-orange-500' : 'bg-blue-500'}`}></div>

      <div className="flex items-center justify-between mb-4 relative z-10">
        <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${color}`}>
          <Icon size={20} />
        </div>
        <div className="text-[9px] font-black uppercase tracking-[0.2em] text-slate-500">
           {secondary}
        </div>
      </div>
      <div className="flex items-baseline gap-1 relative z-10">
        <span className="text-3xl font-black text-white tracking-tighter italic">{value}</span>
        {subfix && <span className="text-xs font-bold text-slate-500 uppercase">{subfix}</span>}
      </div>
      <div className="text-[10px] font-black text-slate-500 mt-1 uppercase tracking-widest relative z-10">{title}</div>
    </div>
  );

  if (loading && !stats.avg_latency_sec) {
    return <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 animate-pulse">
      {[1, 2, 3, 4].map(i => <div key={i} className="h-32 bg-white/5 rounded-3xl border border-dashed border-white/10" />)}
    </div>;
  }

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-6">
      <MetricCard 
        title="Actions Authorized" 
        value={stats.approved || 0} 
        icon={CheckCircle} 
        color="bg-emerald-500/10 text-emerald-500"
        secondary={`${approvalRate}% Pass Rate`}
      />
      <MetricCard 
        title="Interventions" 
        value={stats.rejected || 0} 
        icon={XCircle} 
        color="bg-red-500/10 text-red-500"
        secondary="Security Blocked"
      />
      <MetricCard 
        title="Auth Latency" 
        value={stats.avg_latency_sec || 0} 
        subfix="sec"
        icon={Clock} 
        color="bg-blue-500/10 text-blue-400"
        secondary="Telemetry SLA"
      />
      <MetricCard 
        title="Needs Review" 
        value={stats.pending || 0} 
        icon={Shield} 
        color="bg-orange-500/10 text-orange-400"
        secondary="Shadow Queue"
      />
    </div>
  );
}
