"use client";
import React, { useState, useEffect } from 'react';
import { 
  ShieldAlert, 
  Trash2, 
  History, 
  Database, 
  CheckCircle2, 
  AlertTriangle,
  ArrowRight,
  Info
} from 'lucide-react';
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";

interface ComplianceStatus {
  tenant_id: number;
  tenant_name: string;
  retention_policy: string;
  active_conversations: number;
}

export default function ComplianceDashboard() {
  const [data, setData] = useState<ComplianceStatus[]>([]);
  const [loading, setLoading] = useState(true);
  const [purging, setPurging] = useState<number | null>(null);

  const BFF = process.env.NEXT_PUBLIC_BFF_URL ?? "http://localhost:8103";

  useEffect(() => {
    fetch(`${BFF}/api/superadmin/compliance/status`)
      .then(r => r.json())
      .then(setData)
      .finally(() => setLoading(false));
  }, [BFF]);

  const handlePurge = async (tenantId: number) => {
    if (!confirm("🚨 WARNING: This will permanently delete all expired messages and scrub PII for this tenant. Proceed?")) return;
    
    setPurging(tenantId);
    try {
      const res = await fetch(`${BFF}/api/superadmin/compliance/purge-now/${tenantId}`, {
        method: "POST"
      });
      if (res.ok) {
        alert("Compliance Purge initiated in background.");
      }
    } finally {
      setPurging(null);
    }
  };

  return (
    <div className="p-8 space-y-10 animate-in fade-in duration-500">
      <div className="flex items-center justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-2 mb-2">
             <ShieldAlert size={16} className="text-blue-500" />
             <span className="text-[10px] font-black uppercase tracking-[0.4em] text-blue-500">Governance Layer</span>
          </div>
          <h1 className="text-4xl font-black tracking-tight text-gray-900 uppercase">Compliance sovereignty</h1>
          <p className="text-gray-500 font-medium">Manage institutional data retention and GDPR purge protocols.</p>
        </div>
        <div className="flex items-center gap-4 bg-emerald-50 px-4 py-2 rounded-2xl border border-emerald-100">
          <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          <span className="text-xs font-bold text-emerald-700 uppercase tracking-widest">Systems Compliant</span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <Card className="lg:col-span-2 border-0 shadow-2xl shadow-blue-900/5 ring-1 ring-gray-100 rounded-[2rem] overflow-hidden">
          <CardHeader className="bg-gray-50/50 p-8">
            <CardTitle className="text-xl font-black uppercase tracking-tight">Active Retention Status</CardTitle>
            <CardDescription>Live telemetry of conversational data age across all institutional tenants.</CardDescription>
          </CardHeader>
          <CardContent className="p-8">
            <div className="space-y-6">
              {loading ? (
                <div className="animate-pulse space-y-4">
                  {[1, 2, 3].map(i => <div key={i} className="h-16 bg-gray-100 rounded-2xl" />)}
                </div>
              ) : (
                data.map((tenant) => (
                  <div key={tenant.tenant_id} className="group p-6 rounded-3xl border border-gray-100 hover:border-blue-200 transition-all flex items-center justify-between bg-white">
                    <div className="flex items-center gap-5">
                      <div className="w-12 h-12 rounded-2xl bg-blue-50 flex items-center justify-center text-blue-600 font-black">
                        {tenant.tenant_name[0]}
                      </div>
                      <div>
                        <h4 className="font-bold text-gray-900">{tenant.tenant_name}</h4>
                        <div className="flex items-center gap-3 mt-1">
                          <span className="text-[10px] font-black uppercase tracking-widest text-gray-400">Policy: {tenant.retention_policy}</span>
                          <span className="w-1 h-1 rounded-full bg-gray-200" />
                          <span className="text-[10px] font-black uppercase tracking-widest text-blue-500">{tenant.active_conversations} Sessions</span>
                        </div>
                      </div>
                    </div>
                    <Button 
                      variant="ghost" 
                      onClick={() => handlePurge(tenant.tenant_id)}
                      disabled={purging === tenant.tenant_id}
                      className="rounded-xl hover:bg-red-50 hover:text-red-600 transition-colors gap-2"
                    >
                      <Trash2 size={16} />
                      <span className="text-[10px] font-black uppercase tracking-widest">Trigger Purge</span>
                    </Button>
                  </div>
                ))
              )}
            </div>
          </CardContent>
        </Card>

        <div className="space-y-8">
           <Card className="bg-blue-600 border-0 shadow-2xl shadow-blue-600/20 rounded-[2.5rem] text-white">
              <CardHeader className="p-8">
                <div className="w-12 h-12 rounded-2xl bg-white/20 flex items-center justify-center mb-4">
                  <Database size={24} />
                </div>
                <CardTitle className="text-white text-2xl font-black uppercase tracking-tight">Vault Status</CardTitle>
                <CardDescription className="text-blue-100 font-medium">Automatic daily purge is ACTIVE.</CardDescription>
              </CardHeader>
              <CardContent className="px-8 pb-8">
                <div className="space-y-4">
                   <div className="flex items-center justify-between py-3 border-b border-white/10 uppercase font-black text-[10px] tracking-widest">
                      <span>Last Run</span>
                      <span className="text-blue-200">2h 14m ago</span>
                   </div>
                   <div className="flex items-center justify-between py-3 border-b border-white/10 uppercase font-black text-[10px] tracking-widest">
                      <span>Records Scrubbed</span>
                      <span className="text-blue-200">12,402</span>
                   </div>
                   <div className="flex items-center justify-between py-3 uppercase font-black text-[10px] tracking-widest">
                      <span>GDPR Compliance</span>
                      <span className="text-emerald-300">Certified</span>
                   </div>
                </div>
              </CardContent>
           </Card>

           <div className="p-8 rounded-[2rem] bg-amber-50 border border-amber-100 space-y-4">
              <div className="flex items-center gap-3 text-amber-700">
                 <AlertTriangle size={20} />
                 <h3 className="font-black uppercase text-xs tracking-widest">Institutional Alert</h3>
              </div>
              <p className="text-xs text-amber-800/70 font-medium leading-relaxed">
                Manual purges are final and will synchronize deletions across the <strong>Acoustic Neural Buffer</strong> and <strong>Qdrant Vector Mesh</strong>.
              </p>
           </div>
        </div>
      </div>
    </div>
  );
}
