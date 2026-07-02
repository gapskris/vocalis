'use client';
import { useState, useEffect, useCallback } from 'react';
import { fetchWithAuth } from '@/lib/api';
import { useRouter } from 'next/navigation';

export function useVocalisOps() {
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [bots, setBots] = useState<any[]>([]);
  const [tenantMetrics, setTenantMetrics] = useState<any>(null);
  const [costDistribution, setCostDistribution] = useState<any[]>([]);
  const [isSuperAdmin, setIsSuperAdmin] = useState(false);
  const [analytics, setAnalytics] = useState<any>(null);
  const [allTenants, setAllTenants] = useState<any[]>([]);

  const fetchBots = useCallback(async () => {
    try {
      const userRole = typeof window !== 'undefined' ? localStorage.getItem('user_role') : null;
      const isAdmin = userRole === 'super_admin';
      const endpoint = isAdmin ? '/api/super-admin/bots' : '/api/bots';
      const response = await fetchWithAuth(`/api/proxy${endpoint}`);
      if (response.ok) {
        setBots(await response.json());
      }
    } catch (e) {
      console.error('Failed to fetch bots', e);
    }
  }, []);

  const fetchTenantMetrics = useCallback(async () => {
    try {
      const userRole = typeof window !== 'undefined' ? localStorage.getItem('user_role') : null;
      const isAdmin = userRole === 'super_admin';
      const endpoint = isAdmin ? '/api/super-admin/platform-metrics' : '/api/tenant/metrics';
      const response = await fetchWithAuth(`/api/proxy${endpoint}`);
      if (response.ok) {
        setTenantMetrics(await response.json());
      }
    } catch (e) {
      console.error('Failed to fetch metrics', e);
    }
  }, []);

  const fetchCostDistribution = useCallback(async () => {
    try {
      const userRole = typeof window !== 'undefined' ? localStorage.getItem('user_role') : null;
      const isAdmin = userRole === 'super_admin';
      const endpoint = isAdmin ? '/api/super-admin/analytics/cost-per-bot' : '/api/tenant/analytics/cost-per-bot';
      const response = await fetchWithAuth(`/api/proxy${endpoint}`);
      if (response.ok) {
        setCostDistribution(await response.json());
      }
    } catch (e) {
      console.error('Failed to fetch cost distribution', e);
    }
  }, []);

  const fetchSuperAdminData = useCallback(async () => {
    try {
      const [analyticsRes, tenantsRes] = await Promise.all([
        fetchWithAuth('/api/proxy/api/super-admin/analytics'),
        fetchWithAuth('/api/proxy/api/super-admin/tenants')
      ]);
      if (analyticsRes.ok) setAnalytics(await analyticsRes.json());
      if (tenantsRes.ok) {
        const data = await tenantsRes.json();
        setAllTenants(data.tenants || []);
      }
    } catch (e) {
      console.error('Failed to fetch super admin data', e);
    }
  }, []);

  useEffect(() => {
    const userRole = typeof window !== 'undefined' ? localStorage.getItem('user_role') : null;
    const isSup = userRole === 'super_admin';
    setIsSuperAdmin(isSup);

    const init = async () => {
      setLoading(true);
      await Promise.all([
        fetchBots(),
        fetchTenantMetrics(),
        fetchCostDistribution()
      ]);
      if (isSup) {
        await fetchSuperAdminData();
      }
      setLoading(false);
    };

    init();
    
    // Auto-refresh every 60s
    const interval = setInterval(init, 60000);
    return () => clearInterval(interval);
  }, [fetchBots, fetchTenantMetrics, fetchCostDistribution, fetchSuperAdminData]);

  return {
    loading,
    bots,
    tenantMetrics,
    costDistribution,
    isSuperAdmin,
    analytics,
    allTenants,
    refresh: fetchData
  };

  async function fetchData() {
    setLoading(true);
    await Promise.all([
      fetchBots(),
      fetchTenantMetrics(),
      fetchCostDistribution()
    ]);
    setLoading(false);
  }
}
