import React, { useState } from 'react';
import {
  Globe,
  RefreshCw,
  AlertCircle,
  CheckCircle,
  HardDrive,
  FileJson,
  ShieldCheck,
  FileText,
  Upload
} from 'lucide-react';
import { fetchWithAuth, fetchWithAuthFormData } from '@/lib/api';
import { useDesignSystem } from '@/app/context/DesignSystemContext';

interface KnowledgeConnectorsProps {
  botId: number;
  tenantId: string;
  onSyncStarted?: () => void;
  isStealthMode?: boolean;
}

export default function KnowledgeConnectors({
  botId,
  tenantId,
  onSyncStarted,
  isStealthMode = true,
}: KnowledgeConnectorsProps) {
  const { designMode } = useDesignSystem();
  const isModern = designMode === 'modern';
  const [activeTab, setActiveTab] = useState<'website' | 'drive' | 'file'>('website');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  // Website State
  const [url, setUrl] = useState('');
  const [depth, setDepth] = useState(1);

  // Drive State
  const [folderId, setFolderId] = useState('');
  const [credsJson, setCredsJson] = useState('');

  const [isSyncing, setIsSyncing] = useState(false);
  const [status, setStatus] = useState<'idle' | 'success' | 'error'>('idle');
  const [message, setMessage] = useState('');

  const handleSync = async () => {
    setIsSyncing(true);
    setStatus('idle');
    setMessage('');

    try {
      let response: Response;

      if (activeTab === 'file') {
        if (!selectedFile) {
          setIsSyncing(false);
          return;
        }
        const formData = new FormData();
        formData.append('file', selectedFile);
        formData.append('bot_id', botId.toString());
        response = await fetchWithAuthFormData('/api/proxy/api/upload', formData);
      } else {
        let endpoint = '';
        let payload: any = {};

        if (activeTab === 'website') {
          if (!url) {
            setIsSyncing(false);
            return;
          }
          endpoint = '/api/proxy/api/sync/website';
          payload = {
            bot_id: botId,
            url: url,
          };
        } else {
          if (!folderId) {
            setIsSyncing(false);
            return;
          }
          endpoint = '/api/proxy/api/sync/drive';
          payload = {
            bot_id: botId,
            drive_url: folderId,
          };
        }

        response = await fetchWithAuth(endpoint, {
            method: 'POST',
            body: JSON.stringify(payload)
        });
      }
      
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        console.error('[KnowledgeConnectors] Sync failed:', response.status, errorData);
        setStatus('error');
        setMessage(errorData.detail || errorData.message || `Server error (${response.status})`);
        return;
      }

      const data = await response.json();
      console.log('[KnowledgeConnectors] Sync/Upload response:', data);

      // success status can be 'success', 'connector_created' or results check for file
      if (data.status === 'success' || data.status === 'connector_created') {
        setStatus('success');
        let successMsg = '';
        if (activeTab === 'file') {
          successMsg = 'File uploaded and processing started.';
          setSelectedFile(null);
        } else if (activeTab === 'website') {
          successMsg = 'Crawler started successfully.';
          setUrl('');
        } else {
          successMsg = 'Drive sync started successfully.';
          setFolderId('');
        }
        
        setMessage(successMsg);

        // Notify parent to refresh list
        if (onSyncStarted) onSyncStarted();
      } else {
        setStatus('error');
        setMessage(data.message || 'Failed to start sync');
      }
    } catch (err: any) {
      console.error('[KnowledgeConnectors] Error in handleSync:', err);
      setStatus('error');
      setMessage(`Network error occurred: ${err.message || 'Unknown error'}`);
    } finally {
      setIsSyncing(false);
    }
  };

  const handleGoogleAuth = async () => {
    setIsSyncing(true);
    setStatus('idle');
    setMessage('');
    try {
      const resp = await fetchWithAuth(`/api/proxy/api/connectors/google/authorize?bot_id=${bot_id}&connector_type=gdrive`);
      if (resp.ok) {
        const { authorization_url } = await resp.json();
        window.location.href = authorization_url;
      } else {
        const data = await resp.json();
        setStatus('error');
        setMessage(data.detail || 'Failed to initialize Google login.');
      }
    } catch (err: any) {
      setStatus('error');
      setMessage(`Network error: ${err.message || 'Unknown error'}`);
    } finally {
      setIsSyncing(false);
    }
  };

  return (
    <div className={`${isModern ? 'bg-white border-slate-200' : 'bg-slate-900 border-white/10'} border rounded-xl p-6 shadow-2xl space-y-6 transition-colors duration-300`}>
      <div className={`flex items-center justify-between border-b ${isModern ? 'border-slate-100' : 'border-white/10'} pb-4`}>
        <div>
          <h3 className={`text-lg font-bold ${isModern ? 'text-slate-900' : 'text-white'}`}>Knowledge Auto-Sync</h3>
          <p className={`text-sm ${isModern ? 'text-slate-500' : 'text-slate-400'}`}>
            Connect external data sources.
          </p>
        </div>

        {/* Tabs */}
        <div className={`flex ${isModern ? 'bg-slate-100' : 'bg-slate-800'} rounded-lg p-1`}>
          <button
            onClick={() => {
              setActiveTab('website');
              setStatus('idle');
            }}
            className={`px-3 py-1.5 rounded-md text-xs font-bold transition-all flex items-center gap-2 ${activeTab === 'website' ? 'bg-blue-600 text-white shadow-lg' : isModern ? 'text-slate-600 hover:text-blue-600' : 'text-slate-400 hover:text-white'}`}
          >
            <Globe className="w-3.5 h-3.5" />
            Website
          </button>
          <button
            onClick={() => {
              setActiveTab('drive');
              setStatus('idle');
            }}
            className={`px-3 py-1.5 rounded-md text-xs font-bold transition-all flex items-center gap-2 ${activeTab === 'drive' ? 'bg-amber-600 text-white shadow-lg' : isModern ? 'text-slate-600 hover:text-amber-600' : 'text-slate-400 hover:text-white'}`}
          >
            <HardDrive className="w-3.5 h-3.5" />
            Google Drive
          </button>
          <button
            onClick={() => {
              setActiveTab('file');
              setStatus('idle');
            }}
            className={`px-3 py-1.5 rounded-md text-xs font-bold transition-all flex items-center gap-2 ${activeTab === 'file' ? 'bg-emerald-600 text-white shadow-lg' : isModern ? 'text-slate-600 hover:text-emerald-600' : 'text-slate-400 hover:text-white'}`}
          >
            <FileText className="w-3.5 h-3.5" />
            Local Documents
          </button>
        </div>
      </div>

      <div className="space-y-4">
        {activeTab === 'website' && (
          <div className="animate-in fade-in slide-in-from-top-2 duration-300 space-y-4">
            <div>
              <label className={`block text-xs font-bold uppercase ${isModern ? 'text-slate-400' : 'text-slate-500'} mb-2`}>
                Target URL
              </label>
              <input
                type="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://example.com/docs"
                className={`w-full ${isModern ? 'bg-slate-50 border-slate-200 text-slate-900' : 'bg-slate-800 border-slate-700 text-white'} border rounded-lg px-4 py-3 focus:outline-none focus:border-blue-500 transition-colors`}
              />
            </div>

            <div>
              <label className={`block text-xs font-bold uppercase ${isModern ? 'text-slate-400' : 'text-slate-500'} mb-2`}>
                Crawl Depth
              </label>
              <select
                value={depth}
                onChange={(e) => setDepth(Number(e.target.value))}
                className={`w-full ${isModern ? 'bg-slate-50 border-slate-200 text-slate-900' : 'bg-slate-800 border-slate-700 text-white'} border rounded-lg px-4 py-3 focus:outline-none focus:border-blue-500 transition-colors`}
              >
                <option value={1}>1 (Single Page)</option>
                <option value={2}>2 (Follow Links Once)</option>
                <option value={3}>3 (Deep Crawl)</option>
              </select>
              <p className={`text-xs ${isModern ? 'text-slate-400' : 'text-slate-500'} mt-2`}>
                Higher depth takes longer but captures more context.
              </p>
            </div>
          </div>
        )}

        {activeTab === 'file' && (
          <div className="animate-in fade-in slide-in-from-top-2 duration-300 space-y-4">
            <div 
              className={`w-full border-2 border-dashed ${isModern ? 'border-slate-200 bg-slate-50 hover:border-emerald-500' : 'border-white/10 bg-white/5 hover:border-emerald-500/50'} rounded-xl p-8 transition-all flex flex-col items-center justify-center text-center group cursor-pointer relative`}
              onClick={() => document.getElementById('file-upload-input')?.click()}
            >
              <input 
                id="file-upload-input"
                type="file" 
                className="hidden" 
                onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                accept=".pdf,.txt,.docx,.md"
              />
              {selectedFile ? (
                <div className="flex flex-col items-center gap-3">
                  <CheckCircle className="w-12 h-12 text-emerald-500 animate-in zoom-in duration-500" />
                  <div className="space-y-1">
                    <p className={`text-sm font-bold ${isModern ? 'text-slate-900' : 'text-white'}`}>{selectedFile.name}</p>
                    <p className={`text-[10px] uppercase font-black tracking-widest text-slate-500`}>
                      {(selectedFile.size / 1024).toFixed(1)} KB • READY FOR INGESTION
                    </p>
                  </div>
                  <button 
                    onClick={(e) => {
                      e.stopPropagation();
                      setSelectedFile(null);
                    }}
                    className="text-[10px] font-black uppercase tracking-widest text-red-500 hover:text-red-400 underline underline-offset-4"
                  >
                    Remove File
                  </button>
                </div>
              ) : (
                <div className="flex flex-col items-center gap-4">
                  <div className={`w-16 h-16 rounded-3xl ${isModern ? 'bg-white' : 'bg-slate-800'} flex items-center justify-center shadow-2xl group-hover:scale-110 transition-transform`}>
                    <Upload className="w-8 h-8 text-emerald-500" />
                  </div>
                  <div className="space-y-2">
                    <p className={`text-sm font-bold ${isModern ? 'text-slate-900' : 'text-white'}`}>Select Institutional Document</p>
                    <p className={`text-[10px] uppercase font-black tracking-widest ${isModern ? 'text-slate-400' : 'text-slate-500'}`}>
                      Supports PDF, TXT, DOCX, MD (Max 25MB)
                    </p>
                  </div>
                </div>
              )}
            </div>
            
            <div className={`p-4 rounded-xl ${isModern ? 'bg-amber-50 text-amber-800' : 'bg-emerald-500/5 text-emerald-400'} text-[10px] font-black uppercase tracking-widest border ${isModern ? 'border-amber-100' : 'border-emerald-500/20'} flex items-center gap-3`}>
               <ShieldCheck size={14} className="shrink-0" />
               Sovereign Node protection active: All documents are encrypted pre-ingestion.
            </div>
          </div>
        )}

        {activeTab === 'drive' && (
          <div className="animate-in fade-in slide-in-from-top-2 duration-300 space-y-4">
            <div className={`${isModern ? 'bg-blue-50 border-blue-200 text-blue-800' : 'bg-blue-500/10 border-blue-500/20 text-blue-200'} border rounded-lg p-3 text-[10px] flex items-center gap-2 italic`}>
               <ShieldCheck size={14} className="text-blue-500" />
               Standard OAuth2 mode is recommended for maximum security and ease of use.
            </div>

            <button 
              type="button"
              onClick={handleGoogleAuth}
              disabled={isSyncing}
              className={`w-full flex items-center justify-center gap-3 p-4 rounded-xl border font-bold transition-all ${
                isModern ? 'bg-white hover:bg-slate-50 border-slate-200 shadow-sm' : 'bg-white/5 hover:bg-white/10 border-white/10'
              }`}
            >
              {isSyncing ? <RefreshCw className="animate-spin" size={20} /> : <img src="https://www.google.com/favicon.ico" className="w-5 h-5" alt="Google" />}
              Sign in with Google
            </button>

            <div className="relative py-2">
              <div className="absolute inset-0 flex items-center"><div className="w-full border-t border-slate-200 opacity-20"></div></div>
              <div className="relative flex justify-center text-[10px] uppercase font-bold text-body-muted"><span className={`${isModern ? 'bg-white' : 'bg-slate-900'} px-2`}>Manual Configuration</span></div>
            </div>

            <div>
              <label className={`block text-xs font-bold uppercase ${isModern ? 'text-slate-400' : 'text-slate-500'} mb-2`}>
                Folder ID (Specific folder to sync)
              </label>
              <input
                type="text"
                value={folderId}
                onChange={(e) => setFolderId(e.target.value)}
                placeholder="e.g. 1A2B3C4D5E6F7G8H9I0J"
                className={`w-full ${isModern ? 'bg-slate-50 border-slate-200 text-slate-900' : 'bg-slate-800 border-slate-700 text-white'} border rounded-lg px-4 py-3 focus:outline-none focus:border-amber-500 transition-colors font-mono`}
              />
            </div>

            {!isStealthMode && (
              <div>
                <label className={`block text-xs font-bold uppercase ${isModern ? 'text-slate-400' : 'text-slate-500'} mb-2 flex items-center gap-2`}>
                  <FileJson className="w-3 h-3" />
                  Service Account JSON (Optional)
                </label>
                <textarea
                  value={credsJson}
                  onChange={(e) => setCredsJson(e.target.value)}
                  placeholder='{"type": "service_account", ...}'
                  rows={3}
                  className={`w-full ${isModern ? 'bg-slate-50 border-slate-200 text-slate-900' : 'bg-slate-800 border-slate-700 text-white'} border rounded-lg px-4 py-3 focus:outline-none focus:border-amber-500 transition-colors font-mono text-xs`}
                />
                <p className={`text-xs ${isModern ? 'text-slate-400' : 'text-slate-500'} mt-2`}>
                  Leave empty if configured on server (credentials.json).
                </p>
              </div>
            )}
          </div>
        )}

        {status === 'success' && (
          <div className={`flex items-center gap-2 p-3 ${isModern ? 'bg-green-50 border-green-100 text-green-700' : 'bg-green-500/10 border-green-500/20 text-green-400'} border rounded-lg text-sm`}>
            <CheckCircle className="w-4 h-4" />
            {message}
          </div>
        )}

        {status === 'error' && (
          <div className={`flex items-center gap-2 p-3 ${isModern ? 'bg-red-50 border-red-100 text-red-700' : 'bg-red-500/10 border-red-500/20 text-red-400'} border rounded-lg text-sm`}>
            <AlertCircle className="w-4 h-4" />
            {message}
          </div>
        )}

        <button
          onClick={handleSync}
          disabled={isSyncing || (activeTab === 'website' ? !url : !folderId)}
          className={`w-full flex items-center justify-center gap-2 font-bold py-3 rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed ${activeTab === 'website' ? 'bg-blue-600 hover:bg-blue-500' : 'bg-amber-600 hover:bg-amber-500'} text-white`}
        >
          {isSyncing ? (
            <>
              <RefreshCw className="w-4 h-4 animate-spin" />
              Syncing...
            </>
          ) : (
            <>
              <RefreshCw className="w-4 h-4" />
              Start Sync
            </>
          )}
        </button>
      </div>
    </div>
  );
}
