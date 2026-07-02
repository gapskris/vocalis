import React, { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import { Shield, Search, User, Calendar, Activity, X, Copy, Check } from 'lucide-react';
import { format } from 'date-fns';
import { useDesignSystem } from '../app/context/DesignSystemContext';
import { fetchWithAuth } from '@/lib/api';

interface AuditLog {
  id: number;
  user_id: number | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  audit_metadata: any;
  created_at: string;
}

interface MetadataModalProps {
  isOpen: boolean;
  onClose: () => void;
  log: AuditLog;
  designMode: 'modern' | 'classic';
}

function MetadataModal({ isOpen, onClose, log, designMode }: MetadataModalProps) {
  const [copied, setCopied] = useState(false);
  const isModern = designMode === 'modern';

  useEffect(() => {
    if (copied) {
      const timer = setTimeout(() => setCopied(false), 2000);
      return () => clearTimeout(timer);
    }
  }, [copied]);

  if (!isOpen) return null;

  const handleCopy = () => {
    navigator.clipboard.writeText(JSON.stringify(log.audit_metadata || {}, null, 2));
    setCopied(true);
  };

  const hasMetadata = log.audit_metadata && Object.keys(log.audit_metadata).length > 0;

  return createPortal(
    <div 
      className="fixed inset-0 z-[200] flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-in fade-in duration-200"
      onClick={onClose}
    >
      <div 
        className={`w-full max-w-2xl rounded-2xl shadow-2xl overflow-hidden flex flex-col animate-in zoom-in-95 duration-200 ${
          isModern ? 'bg-white border-slate-200' : 'bg-slate-900 border-white/10'
        } border`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className={`flex items-center justify-between p-6 border-b ${isModern ? 'bg-slate-50 border-slate-200' : 'bg-white/5 border-white/5'}`}>
          <div className="flex items-center gap-3">
            <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${isModern ? 'bg-blue-50 text-blue-600' : 'bg-blue-500/20 text-blue-400'}`}>
              <Activity size={20} />
            </div>
            <div>
              <h3 className={`text-lg font-bold ${isModern ? 'text-slate-900' : 'text-white'}`}>Audit Event Metadata</h3>
              <p className="text-xs text-slate-500 font-mono">{log.action} • {log.id}</p>
            </div>
          </div>
          <button onClick={onClose} className={`p-2 rounded-lg transition-colors ${isModern ? 'text-slate-400 hover:bg-slate-200 hover:text-slate-900' : 'text-slate-500 hover:bg-white/10 hover:text-white'}`}>
            <X size={20} />
          </button>
        </div>

        <div className="p-6 flex-1 overflow-y-auto max-h-[60vh]">
          <div className="flex justify-between items-center mb-4">
            <span className={`text-[10px] font-bold uppercase tracking-widest ${isModern ? 'text-slate-400' : 'text-slate-500'}`}>Payload Data</span>
            {hasMetadata && (
              <button 
                onClick={handleCopy}
                className={`flex items-center gap-1.5 text-xs font-bold transition-all px-3 py-1.5 rounded-lg ${
                  copied 
                    ? 'bg-emerald-500/20 text-emerald-500' 
                    : isModern ? 'bg-slate-100 text-slate-600 hover:bg-slate-200' : 'bg-white/5 text-slate-400 hover:bg-white/10'
                }`}
              >
                {copied ? <><Check size={14} /> Copied</> : <><Copy size={14} /> Copy JSON</>}
              </button>
            )}
          </div>
          
          {hasMetadata ? (
            <pre className={`text-xs font-mono p-4 rounded-xl border overflow-x-auto whitespace-pre-wrap leading-relaxed ${
              isModern ? 'bg-slate-50 border-slate-200 text-slate-700' : 'bg-black/40 border-white/5 text-blue-300'
            }`}>
              {JSON.stringify(log.audit_metadata, null, 2)}
            </pre>
          ) : (
            <div className={`flex flex-col items-center justify-center py-12 rounded-xl border border-dashed ${
              isModern ? 'bg-slate-50 border-slate-200 text-slate-500' : 'bg-white/5 border-white/10 text-slate-500'
            }`}>
              <Activity size={32} className="mb-3 opacity-20" />
              <p className="text-sm font-medium italic">No additional metadata recorded for this event.</p>
              <p className="text-[10px] mt-1 uppercase tracking-wider opacity-60">This action ( {log.action} ) is structural and self-contained.</p>
            </div>
          )}
        </div>


        <div className={`p-6 border-t flex justify-end ${isModern ? 'bg-slate-50 border-slate-200' : 'bg-white/5 border-white/5'}`}>
          <button 
            onClick={onClose}
            className={`px-6 py-2 rounded-xl text-sm font-bold transition-all ${
              isModern ? 'bg-slate-900 text-white hover:bg-slate-800' : 'bg-white/10 text-white hover:bg-white/20'
            }`}
          >
            Close Inspector
          </button>
        </div>
      </div>
    </div>,
    document.body
  );
}

export default function AuditLogView() {
  const { designMode } = useDesignSystem();
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedLog, setSelectedLog] = useState<AuditLog | null>(null);

  useEffect(() => {
    fetchLogs();
  }, []);

  const fetchLogs = async () => {
    try {
      console.log("[AuditLogView] Fetching logs via proxy...");
      const resp = await fetchWithAuth('/api/proxy/api/tenant/audit-logs');
      if (resp.ok) {
        const data = await resp.json();
        console.log(`[AuditLogView] Received ${Array.isArray(data) ? data.length : 0} logs.`);
        setLogs(Array.isArray(data) ? data : []);
      } else {
        console.error("[AuditLogView] Fetch failed:", resp.status, resp.statusText);
      }
    } catch (err) {
      console.error("[AuditLogView] API Error:", err);
    } finally {
      setLoading(false);
    }
  };

  const filteredLogs = logs.filter(log => 
    log.action.toLowerCase().includes(searchTerm.toLowerCase()) ||
    log.resource_type.toLowerCase().includes(searchTerm.toLowerCase()) ||
    (log.resource_id && log.resource_id.includes(searchTerm))
  );

  const isModern = designMode === 'modern';

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className={`text-2xl font-bold flex items-center gap-3 ${isModern ? 'text-slate-900' : 'text-white'}`}>
            <Shield className="text-red-500" size={24} /> Compliance Audit Hub
          </h2>
          <p className={`${isModern ? 'text-slate-500' : 'text-slate-400'} text-sm`}>Security & Governance Center: Who did what, and when.</p>
        </div>
        
        <div className="relative">
          <Search className={`absolute left-3 top-1/2 -translate-y-1/2 ${isModern ? 'text-slate-400' : 'text-slate-500'}`} size={18} />
          <input 
            type="text"
            placeholder="Search actions..."
            className={`pl-10 pr-4 py-2 border rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/50 w-64 transition-all
              ${isModern 
                ? 'bg-slate-50 border-slate-200 text-slate-900 placeholder:text-slate-400' 
                : 'bg-white/5 border-white/10 text-white'}`}
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>
      </div>

      <div className={`${isModern ? 'bg-white border-slate-200 shadow-sm' : 'glass-panel border-white/10'} rounded-2xl overflow-hidden border transition-all`}>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className={`text-xs font-bold uppercase tracking-wider ${isModern ? 'bg-slate-50 text-slate-500' : 'bg-white/5 text-slate-400'}`}>
                <th className="px-6 py-4">Action</th>
                <th className="px-6 py-4">Resource</th>
                <th className="px-6 py-4">Actor</th>
                <th className="px-6 py-4">Timestamp</th>
                <th className="px-6 py-4 text-right">Details</th>
              </tr>
            </thead>
            <tbody className={`divide-y ${isModern ? 'divide-slate-100' : 'divide-white/5'}`}>
              {loading ? (
                <tr>
                  <td colSpan={5} className="px-6 py-12 text-center text-slate-500 italic">Deep scanning audit trail...</td>
                </tr>
              ) : filteredLogs.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-6 py-12 text-center text-slate-500 font-medium">No audit logs found matching your criteria.</td>
                </tr>
              ) : filteredLogs.map((log) => (
                <tr key={log.id} className={`transition-colors text-sm ${isModern ? 'hover:bg-slate-50' : 'hover:bg-white/5'}`}>
                  <td className="px-6 py-4">
                    <span className={`px-2 py-1 rounded text-xs font-mono font-bold ${
                      log.action.includes('DELETE') ? 'bg-red-500/20 text-red-600' :
                      log.action.includes('CREATE') ? 'bg-emerald-500/20 text-emerald-600' :
                      'bg-blue-500/20 text-blue-600'
                    }`}>
                      {log.action}
                    </span>
                  </td>
                  <td className="px-6 py-4">
                    <div className="flex flex-col">
                      <span className={`font-semibold ${isModern ? 'text-slate-900' : 'text-white'}`}>{log.resource_type}</span>
                      <span className={`text-xs font-mono italic ${isModern ? 'text-slate-400' : 'text-slate-500'}`}>{log.resource_id || 'N/A'}</span>
                    </div>
                  </td>
                  <td className={`px-6 py-4 ${isModern ? 'text-slate-600' : 'text-slate-300'}`}>
                    <div className="flex items-center gap-2">
                      <User size={14} className={isModern ? 'text-slate-400' : 'text-slate-500'} />
                      {log.user_id || 'System'}
                    </div>
                  </td>
                  <td className={`px-6 py-4 font-mono text-xs ${isModern ? 'text-slate-500' : 'text-slate-400'}`}>
                    <div className="flex items-center gap-2">
                      <Calendar size={14} />
                      {format(new Date(log.created_at), 'yyyy-MM-dd HH:mm:ss')}
                    </div>
                  </td>
                  <td className="px-6 py-4 text-right">
                    <button 
                      className="text-blue-500 hover:text-blue-600 flex items-center gap-1 text-xs font-bold ml-auto"
                      onClick={() => setSelectedLog(log)}
                    >
                      <Activity size={14} /> View Data
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className={`${isModern ? 'bg-blue-50 border-blue-100' : 'bg-blue-500/10 border-blue-500/20'} border p-4 rounded-xl flex items-start gap-4 transition-all`}>
        <div className={`p-2 rounded-lg ${isModern ? 'bg-blue-100 text-blue-600' : 'bg-blue-500/20 text-blue-400'}`}>
          <Shield size={20} />
        </div>
        <div>
          <h4 className={`text-sm font-bold mb-1 ${isModern ? 'text-blue-900' : 'text-white'}`}>Governance Insight</h4>
          <p className={`text-xs leading-relaxed ${isModern ? 'text-blue-700' : 'text-slate-400'}`}>
            Audit logs are retained for 30 days by default. For specialized compliance exports (SOC2/GDPR) or chain-of-custody verification, please contact the security team.
          </p>
        </div>
      </div>

      {selectedLog && (
        <MetadataModal 
          isOpen={!!selectedLog} 
          onClose={() => setSelectedLog(null)} 
          log={selectedLog} 
          designMode={designMode as 'modern' | 'classic'}
        />
      )}
    </div>
  );
}
