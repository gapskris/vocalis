'use client';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { useDesignSystem } from '../app/context/DesignSystemContext';

interface BotCost {
  bot_name: string;
  query_count: number;
  total_spend: number;
  actual_llm_cost?: number;
}

interface CreditChartProps {
  data?: BotCost[];
  loading?: boolean;
}

const BAR_COLORS = ['#3b82f6', '#8b5cf6', '#10b981', '#f59e0b', '#ef4444', '#06b6d4', '#ec4899'];

interface CustomTooltipProps {
  active?: boolean;
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  payload?: Record<string, any>[];
  label?: string;
  designMode: string;
}

const CustomTooltip = ({ active, payload, label, designMode }: CustomTooltipProps) => {
  if (active && payload && payload.length) {
    const data = payload[0].payload;
    const isModern = designMode === 'modern';
    return (
      <div style={{
        background: isModern ? '#fff' : '#1e293b',
        border: isModern ? '1px solid #e2e8f0' : '1px solid rgba(255,255,255,0.1)',
        borderRadius: 12,
        padding: '10px 14px',
        boxShadow: isModern ? '0 10px 15px -3px rgba(0, 0, 0, 0.05)' : '0 10px 15px -3px rgba(0, 0, 0, 0.3)'
      }}>
        <p style={{ fontWeight: 600, color: isModern ? '#1e293b' : '#f8fafc', marginBottom: 4 }}>{label}</p>
        <p style={{ color: '#3b82f6', fontSize: 13, fontWeight: 700 }}>
          🛡️ ${payload[0].value.toFixed(2)} Value Created
        </p>
        {data.actual_llm_cost !== undefined && (
          <p style={{ color: isModern ? '#64748b' : '#94a3b8', fontSize: 11, marginTop: 4 }}>
            API Cost: <span style={{ color: isModern ? '#e11d48' : '#fb7185' }}>${data.actual_llm_cost.toFixed(4)}</span>
          </p>
        )}
        {data.query_count !== undefined && (
          <p style={{ color: isModern ? '#94a3b8' : '#64748b', fontSize: 10, marginTop: 2 }}>
            {data.query_count} queries handled
          </p>
        )}
      </div>
    );
  }
  return null;
};

export default function CreditChart({ data = [], loading = false }: CreditChartProps) {
  const { designMode } = useDesignSystem();
  const chartData = data.map(d => ({
    name: d.bot_name.length > 14 ? d.bot_name.substring(0, 14) + '…' : d.bot_name,
    full_name: d.bot_name,
    spend: parseFloat(d.total_spend.toFixed(2)),
    query_count: d.query_count,
    actual_llm_cost: d.actual_llm_cost,
  }));

  const totalSpend = data.reduce((sum, d) => sum + d.total_spend, 0);

  return (
    <div className="card-container p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className={`text-lg font-bold ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>Cost Attribution by Bot</h3>
          <p className={`text-xs mt-1 ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>
            Total Workspace Value: <span className="font-bold text-blue-500">${totalSpend.toFixed(2)}</span>
            {data.length > 0 && <span className="ml-2 text-slate-500">across {data.length} bot{data.length !== 1 ? 's' : ''}</span>}
          </p>
        </div>
        <span className="text-[10px] font-bold bg-blue-500/10 text-blue-400 px-2 py-1 rounded-md border border-blue-500/20 uppercase tracking-wider">Live</span>
      </div>

      {loading ? (
        <div className="h-[256px] flex items-center justify-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
        </div>
      ) : chartData.length === 0 ? (
        <div className={`h-[200px] flex flex-col items-center justify-center gap-3 border-2 border-dashed rounded-xl ${designMode === 'modern' ? 'bg-slate-50 border-slate-200' : 'border-white/5'}`}>
          <div className="text-2xl">💸</div>
          <div className="text-sm font-bold text-slate-400">No cost data yet</div>
          <div className="text-[10px] text-slate-500 italic">Start chatting with your bots to see attribution</div>
        </div>
      ) : (
        <div className="h-[256px]">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={designMode === 'modern' ? 'rgba(0,0,0,0.05)' : 'rgba(255,255,255,0.05)'} vertical={false} />
              <XAxis 
                dataKey="name" 
                stroke="#64748b" 
                tick={{ fontSize: 10, fill: '#94a3b8' }} 
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                stroke="#64748b"
                tick={{ fontSize: 10, fill: '#94a3b8' }}
                tickFormatter={(v) => `$${v}`}
                width={35}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip content={<CustomTooltip designMode={designMode} />} />
              <Bar dataKey="spend" radius={[4, 4, 0, 0]} barSize={32}>
                {chartData.map((_, index) => (
                  <Cell key={`cell-${index}`} fill={BAR_COLORS[index % BAR_COLORS.length]} fillOpacity={0.8} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
