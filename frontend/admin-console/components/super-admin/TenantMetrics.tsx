'use client';
import { useEffect, useState } from 'react';
import { useDesignSystem } from '../../app/context/DesignSystemContext';
import { Building2, Users, Bot, MessageSquare, Calendar, DollarSign, Calculator } from 'lucide-react';

interface Tenant {
  id: number;
  name: string;
  user_count: number;
  bot_count: number;
  conversation_count: number;
  created_at: string;
  daily_limit: number | null;
  is_stealth: boolean;
}

interface TenantsResponse {
  tenants: Tenant[];
  total: number;
  skip: number;
  limit: number;
}

interface TenantMetricsProps {
  token: string;
}

export default function TenantMetrics({ token }: TenantMetricsProps) {
  const { designMode } = useDesignSystem();
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchTenants();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const fetchTenants = async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await fetch(
        '/api/proxy/api/super-admin/tenants?skip=0&limit=50',
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error(`Failed to fetch tenants: ${response.statusText}`);
      }

      const data: TenantsResponse = await response.json();
      setTenants(data.tenants || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load tenants');
      console.error('Error fetching tenants:', err);
    } finally {
      setLoading(false);
    }
  };

  const updateQuota = async (tenantId: number, newLimit: string) => {
    try {
      const response = await fetch(
        `/api/proxy/api/super-admin/tenants/${tenantId}`,
        {
          method: 'PATCH',
          headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ daily_limit: newLimit === '' ? null : parseFloat(newLimit) }),
        }
      );

      if (response.ok) {
        fetchTenants();
      } else {
        alert('Failed to update quota');
      }
    } catch (err) {
      console.error('Error updating quota:', err);
    }
  };

  const toggleStealth = async (tenantId: number, currentStatus: boolean) => {
    try {
      const response = await fetch(
        `/api/proxy/api/super-admin/tenants/${tenantId}`,
        {
          method: 'PATCH',
          headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ is_stealth: !currentStatus }),
        }
      );

      if (response.ok) {
        fetchTenants();
      } else {
        alert('Failed to toggle stealth mode');
      }
    } catch (err) {
      console.error('Error toggling stealth mode:', err);
    }
  };

  if (loading) {
    return <div className="py-24 text-center text-body-muted animate-pulse">Retrieving tenant intelligence...</div>;
  }

  if (error) {
    return <div className="py-24 text-center text-red-500 font-bold border border-red-500/20 rounded-2xl bg-red-500/5">{error}</div>;
  }

  const totalUsers = tenants.reduce((sum, t) => sum + t.user_count, 0);
  const totalBots = tenants.reduce((sum, t) => sum + t.bot_count, 0);
  const totalConversations = tenants.reduce(
    (sum, t) => sum + t.conversation_count,
    0
  );

  return (
    <div className="card-container p-6">
      <h3 className="text-header-sub mb-8 flex items-center gap-3">
        <Building2 className="text-blue-500" size={24} />
        Tenant Usage Intelligence
      </h3>

      {tenants.length === 0 ? (
        <div className="py-24 text-center text-body-muted italic border-2 border-dashed border-slate-200/50 rounded-2xl">
          No clusters active in this segment
        </div>
      ) : (
        <div className="space-y-6">
          <div className={`overflow-x-auto rounded-xl border ${designMode === 'modern' ? 'border-slate-100 shadow-sm' : 'border-white/5'}`}>
            <table className="w-full border-collapse">
              <thead>
                <tr className={designMode === 'modern' ? 'bg-slate-50' : 'bg-slate-950/50'}>
                  <th className="px-5 py-4 text-left text-label-caps text-slate-500">Tenant</th>
                  <th className="px-5 py-4 text-left text-label-caps text-slate-500"><Users size={12} className="inline mr-1" /> Users</th>
                  <th className="px-5 py-4 text-left text-label-caps text-slate-500"><Bot size={12} className="inline mr-1" /> Bots</th>
                   <th className="px-5 py-4 text-left text-label-caps text-slate-500"><MessageSquare size={12} className="inline mr-1" /> Convs</th>
                   <th className="px-5 py-4 text-left text-label-caps text-slate-500"><DollarSign size={12} className="inline mr-1" /> Daily Quota</th>
                   <th className="px-5 py-4 text-left text-label-caps text-slate-500">Stealth Mode</th>
                   <th className="px-5 py-4 text-left text-label-caps text-slate-500"><Calendar size={12} className="inline mr-1" /> Created</th>
                </tr>
              </thead>
              <tbody className={`divide-y ${designMode === 'modern' ? 'divide-slate-50' : 'divide-white/5'}`}>
                {tenants.map((tenant) => (
                  <tr key={tenant.id} className={`transition-colors ${designMode === 'modern' ? 'hover:bg-slate-50/50' : 'hover:bg-white/[0.02]'}`}>
                    <td className="px-5 py-4">
                      <div className={`font-black text-sm ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>{tenant.name}</div>
                      <div className="text-[10px] text-blue-500 uppercase font-bold tracking-widest mt-1">ID: {tenant.id}</div>
                    </td>
                    <td className={`px-5 py-4 text-sm font-bold ${designMode === 'modern' ? 'text-slate-600' : 'text-slate-400'}`}>
                      {tenant.user_count}
                    </td>
                    <td className={`px-5 py-4 text-sm font-bold ${designMode === 'modern' ? 'text-slate-600' : 'text-slate-400'}`}>
                      {tenant.bot_count}
                    </td>
                     <td className={`px-5 py-4 text-sm font-bold ${designMode === 'modern' ? 'text-slate-600' : 'text-slate-400'}`}>
                       {tenant.conversation_count}
                     </td>
                     <td className="px-5 py-4">
                        <div className="flex items-center gap-2">
                          <span className="text-slate-500 text-xs">$</span>
                          <input 
                            type="number"
                            defaultValue={tenant.daily_limit ?? ''}
                            onBlur={(e) => {
                              if (e.target.value !== (tenant.daily_limit?.toString() ?? '')) {
                                updateQuota(tenant.id, e.target.value);
                              }
                            }}
                            className={`w-24 rounded-lg py-1 px-2.5 text-xs font-bold transition-all outline-none border
                              ${designMode === 'modern' 
                                ? 'bg-slate-100 focus:bg-white border-slate-200 focus:border-blue-500 text-slate-900' 
                                : 'bg-slate-950/50 border-white/10 focus:border-blue-500/50 text-white'}`}
                          />
                        </div>
                     </td>
                     <td className="px-5 py-4">
                        <button
                          onClick={() => toggleStealth(tenant.id, tenant.is_stealth)}
                          className={`px-3 py-1 rounded-full text-[10px] font-black uppercase tracking-tighter transition-all ${
                            tenant.is_stealth 
                              ? 'bg-blue-600/20 text-blue-400 hover:bg-blue-600 hover:text-white' 
                              : 'bg-slate-700/30 text-slate-500 hover:bg-slate-600 hover:text-white'
                          }`}
                        >
                          {tenant.is_stealth ? 'Managed' : 'Power'}
                        </button>
                     </td>
                     <td className="px-5 py-4 text-xs text-slate-500">
                       {new Date(tenant.created_at).toLocaleDateString()}
                     </td>
                  </tr>
                ))}
                {/* Aggregate Row */}
                <tr className={designMode === 'modern' ? 'bg-blue-50/50' : 'bg-blue-600/5'}>
                  <td className={`px-5 py-4 text-sm font-black ${designMode === 'modern' ? 'text-blue-900' : 'text-blue-200'}`}>
                    NETWORK TOTAL
                  </td>
                  <td className={`px-5 py-4 text-sm font-black ${designMode === 'modern' ? 'text-blue-900' : 'text-blue-200'}`}>
                    {totalUsers}
                  </td>
                  <td className={`px-5 py-4 text-sm font-black ${designMode === 'modern' ? 'text-blue-900' : 'text-blue-200'}`}>
                    {totalBots}
                  </td>
                   <td className={`px-5 py-4 text-sm font-black ${designMode === 'modern' ? 'text-blue-900' : 'text-blue-200'}`}>
                     {totalConversations}
                   </td>
                   <td colSpan={3} />
                </tr>
              </tbody>
            </table>
          </div>

          <div className={`p-4 rounded-xl flex items-center gap-4 ${designMode === 'modern' ? 'bg-slate-100/50 text-slate-600' : 'bg-slate-950/50 text-slate-400'} border border-transparent`}>
            <Calculator size={20} className="text-blue-500" />
            <p className="text-xs font-bold leading-relaxed">
              <span className="uppercase tracking-widest text-[10px] block opacity-70">Infrastructure Summary</span>
              {tenants.length} tenants with {totalUsers} users, {totalBots} active bots, and {totalConversations} platform-wide conversations.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
