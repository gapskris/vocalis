import { useState, useEffect } from 'react';
import { X, History, Send, ShieldCheck, Info, Users, Search, Trash2, UserPlus, CheckCircle2 } from 'lucide-react';
import { fetchWithAuth } from '@/lib/api';
import { useDesignSystem } from '../app/context/DesignSystemContext';
import ConfirmModal from './ConfirmModal';

interface EditBotModalProps {
  botId: number;
  currentName: string;
  currentDescription?: string | null;
  currentSystemPrompt?: string | null;
  currentProvider?: string | null;
  currentModel?: string | null;
  currentApiKey?: string | null;
  currentIsPublic?: boolean;
  currentAllowedOrigins?: string[];
  currentAbTestEnabled?: boolean;
  currentVariantAId?: number | null;
  currentVariantBId?: number | null;
  currentVariantSplit?: number;
  currentVoiceBargeInEnabled?: boolean;
  onClose: () => void;
  onSuccess: () => void;
  isStealthMode?: boolean;
}

interface BotTemplate {
  id: number;
  name: string;
  system_prompt: string;
}

interface PromptHistory {
  id: number;
  prompt_text: string;
  version_label?: string | null;
  is_published: boolean;
  created_at: string;
}

interface BotPermission {
  id: number;
  user_id: number;
  user_name: string;
  user_email: string;
  role: string;
  created_at: string;
}

interface UserSearchResult {
  id: number;
  name: string;
  email: string;
  department: string | null;
}

export default function EditBotModal({
  botId,
  currentName,
  currentDescription,
  currentSystemPrompt,
  currentProvider,
  currentModel,
  currentApiKey,
  currentIsPublic,
  currentAllowedOrigins,
  currentAbTestEnabled,
  currentVariantAId,
  currentVariantBId,
  currentVariantSplit,
  currentVoiceBargeInEnabled,
  onClose,
  onSuccess,
  isStealthMode = true,
}: EditBotModalProps) {
  const { designMode } = useDesignSystem();
  const [activeTab, setActiveTab] = useState<'config' | 'history' | 'permissions' | 'abtest'>('config');
  const [mounted, setMounted] = useState(false);
  const [name, setName] = useState(currentName);
  const [description, setDescription] = useState(currentDescription || '');
  const [systemPrompt, setSystemPrompt] = useState(currentSystemPrompt || '');
  const [provider, setProvider] = useState(currentProvider || '');
  const [modelName, setModelName] = useState(currentModel || '');
  const [apiKey, setApiKey] = useState(currentApiKey || '');
  const [isPublic, setIsPublic] = useState(currentIsPublic || false);
  const [allowedOrigins, setAllowedOrigins] = useState(currentAllowedOrigins?.join(', ') || '');
  const [abTestEnabled, setAbTestEnabled] = useState(currentAbTestEnabled || false);
  const [variantAId, setVariantAId] = useState<number | string>(currentVariantAId || '');
  const [variantBId, setVariantBId] = useState<number | string>(currentVariantBId || '');
  const [variantSplit, setVariantSplit] = useState(currentVariantSplit || 0.5);
  const [voiceBargeInEnabled, setVoiceBargeInEnabled] = useState(currentVoiceBargeInEnabled !== undefined ? currentVoiceBargeInEnabled : true);
  const [abMetrics, setAbMetrics] = useState<any>(null);
  const [loadingMetrics, setLoadingMetrics] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [templates, setTemplates] = useState<BotTemplate[]>([]);
  const [showTemplates, setShowTemplates] = useState(false);
  const [history, setHistory] = useState<PromptHistory[]>([]);
  
  // Priya Goal #1: RBAC State
  const [permissions, setPermissions] = useState<BotPermission[]>([]);
  const [userSearch, setUserSearch] = useState('');
  const [revokePermId, setRevokePermId] = useState<number | null>(null);
  const [searchResults, setSearchResults] = useState<UserSearchResult[]>([]);
  const [searchLoading, setSearchLoading] = useState(false);
  const [inviteResult, setInviteResult] = useState<{email: string, pass: string} | null>(null);

  useEffect(() => {
    const loadTemplates = async () => {
      try {
        const response = await fetchWithAuth('/api/proxy/api/bots/templates');
        if (response.ok) {
          const data = await response.json();
          setTemplates(data);
        }
      } catch (err) {
        console.error('Failed to load templates', err);
      }
    };
    loadTemplates();
  }, []);

  const loadHistory = async () => {
    setLoading(true);
    try {
      const resp = await fetchWithAuth(`/api/proxy/api/bots/${botId}/history`);
      if (resp.ok) {
        const data = await resp.json();
        setHistory(data);
      }
    } catch (err) {
      console.error('Failed to load history', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchPermissions = async () => {
    setLoading(true);
    try {
      const resp = await fetchWithAuth(`/api/proxy/api/bots/${botId}/permissions`);
      if (resp.ok) {
        const data = await resp.json();
        setPermissions(data);
      }
    } catch (err) {
      console.error('Failed to load permissions', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    if (activeTab === 'history' || activeTab === 'abtest') {
      loadHistory();
    }
    if (activeTab === 'permissions' || activeTab === 'abtest') {
      fetchPermissions();
    }
  }, [activeTab]);

  const handleUserSearch = async (val: string) => {
    setUserSearch(val);
    if (val.length < 2) {
      setSearchResults([]);
      return;
    }
    setSearchLoading(true);
    try {
      const resp = await fetchWithAuth(`/api/proxy/api/users/search?q=${encodeURIComponent(val)}`);
      if (resp.ok) {
        setSearchResults(await resp.json());
      }
    } catch (e) {
      console.error("User search failed", e);
    } finally {
      setSearchLoading(false);
    }
  };

  const handleInvite = async (email: string, role: string) => {
    setLoading(true);
    try {
      const resp = await fetchWithAuth(`/api/proxy/api/bots/${botId}/invite`, {
        method: 'POST',
        body: JSON.stringify({ email, role })
      });
      if (resp.ok) {
        const data = await resp.json();
        setUserSearch('');
        setSearchResults([]);
        if (data.temp_password) {
          setInviteResult({ email, pass: data.temp_password });
        }
        fetchPermissions();
      } else {
        const data = await resp.json();
        setError(data.detail || "Failed to invite user");
      }
    } catch (e) {
      setError("Failed to invite user");
    } finally {
      setLoading(false);
    }
  };

  const grantPermission = async (userId: number, role: string) => {
    setLoading(true);
    try {
      const resp = await fetchWithAuth(`/api/proxy/api/bots/${botId}/permissions`, {
        method: 'POST',
        body: JSON.stringify({ user_id: userId, role })
      });
      if (resp.ok) {
        setUserSearch('');
        setSearchResults([]);
        fetchPermissions();
      }
    } catch (e) {
      setError("Failed to grant permission");
    } finally {
      setLoading(false);
    }
  };

  const revokePermission = async (permId: number) => {
    setRevokePermId(permId);
  };

  const confirmRevokePermission = async () => {
    if (!revokePermId) return;
    const permId = revokePermId;
    setRevokePermId(null);
    setLoading(true);
    try {
      const resp = await fetchWithAuth(`/api/proxy/api/bots/${botId}/permissions/${permId}`, {
        method: 'DELETE'
      });
      if (resp.ok) {
        fetchPermissions();
      }
    } catch (e) {
      setError("Failed to revoke permission");
    } finally {
      setLoading(false);
    }
  };

  const applyTemplate = (tpl: BotTemplate) => {
    setName(tpl.name);
    setSystemPrompt(tpl.system_prompt);
    setShowTemplates(false);
  };

  const handleSubmit = async (e: React.FormEvent, publish: boolean = false) => {
    if (e) e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const response = await fetchWithAuth(`/api/proxy/api/bots/${botId}`, {
        method: 'PATCH',
        body: JSON.stringify({
          name: name.trim(),
          description: description.trim() || null,
          system_prompt: systemPrompt.trim() || null,
          provider: provider || null,
          model_name: modelName.trim() || null,
          api_key: apiKey.trim() || null,
          is_public: isPublic,
          allowed_origins: allowedOrigins.split(',').map(o => o.trim()).filter(Boolean),
          ab_test_enabled: abTestEnabled,
          variant_a_id: variantAId ? Number(variantAId) : null,
          variant_b_id: variantBId ? Number(variantBId) : null,
          variant_split: Number(variantSplit),
          voice_barge_in_enabled: voiceBargeInEnabled
        }),
      });

      if (response.ok) {
        if (!publish) {
          onSuccess();
          onClose();
        } else {
          const histResp = await fetchWithAuth(`/api/proxy/api/bots/${botId}/history`);
          if (histResp.ok) {
            const histData = await histResp.json();
            const latest = histData[0];
            if (latest) {
              await handlePublish(latest.id);
            }
          }
        }
      } else {
        const data = await response.json();
        setError(data.detail || 'Failed to update bot');
      }
    } catch (err) {
      setError('Network error. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handlePublish = async (versionId: number) => {
    setLoading(true);
    try {
      const resp = await fetchWithAuth(`/api/proxy/api/bots/${botId}/publish/${versionId}`, {
        method: 'POST'
      });
      if (resp.ok) {
        onSuccess();
        onClose();
      } else {
        setError('Failed to publish version');
      }
    } catch (err) {
      setError('Publish error');
    } finally {
      setLoading(false);
    }
  };

  const handleRestore = (text: string) => {
    setSystemPrompt(text);
    setActiveTab('config');
  };

  return (
    <>
      <div className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4 backdrop-blur-sm" onClick={onClose}>
      <div className={`rounded-2xl shadow-2xl max-w-2xl w-full max-h-[90vh] overflow-hidden border flex flex-col ${designMode === 'modern' ? 'bg-white border-slate-200 shadow-xl' : 'bg-slate-900 border-white/10'}`} onClick={(e) => e.stopPropagation()}>
        
        {/* Header */}
        <div className={`flex items-center justify-between p-6 border-b shrink-0 ${designMode === 'modern' ? 'border-slate-200 bg-slate-50/50' : 'border-white/10'}`}>
          <div>
            <h2 className={`text-2xl font-bold ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>Assistant Laboratory</h2>
            <div className="flex gap-4 mt-2">
              <button 
                type="button"
                onClick={(e) => { e.stopPropagation(); setActiveTab('config'); }}
                className={`text-xs font-bold uppercase tracking-widest pb-1 border-b-2 transition-all ${activeTab === 'config' ? 'border-blue-500 text-blue-400' : 'border-transparent text-slate-500 hover:text-slate-300'}`}
              >
                Configuration
              </button>
              <button 
                type="button"
                onClick={(e) => { e.stopPropagation(); setActiveTab('history'); }}
                className={`text-xs font-bold uppercase tracking-widest pb-1 border-b-2 transition-all ${activeTab === 'history' ? 'border-blue-500 text-blue-400' : 'border-transparent text-slate-500 hover:text-slate-300'}`}
              >
                Prompt History
              </button>
              <button 
                type="button"
                onClick={(e) => { e.stopPropagation(); setActiveTab('permissions'); }}
                className={`text-xs font-bold uppercase tracking-widest pb-1 border-b-2 transition-all ${activeTab === 'permissions' ? 'border-blue-500 text-blue-400' : 'border-transparent text-slate-500 hover:text-slate-300'}`}
              >
                Permissions
              </button>
              <button 
                type="button"
                onClick={(e) => { e.stopPropagation(); setActiveTab('abtest'); }}
                className={`text-xs font-bold uppercase tracking-widest pb-1 border-b-2 transition-all ${activeTab === 'abtest' ? 'border-blue-500 text-blue-400' : 'border-transparent text-slate-500 hover:text-slate-300'}`}
              >
                A/B Testing
              </button>
            </div>
          </div>
          <button onClick={onClose} className={`p-2 rounded-lg transition-colors ${designMode === 'modern' ? 'text-slate-500 hover:bg-slate-200 hover:text-slate-900' : 'hover:bg-white/10 text-slate-400 hover:text-white'}`}>
            <X size={20} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto">
          {activeTab === 'config' ? (
            <>
              {/* Template Gallery */}
              {templates.length > 0 && (
                <div className={`px-6 py-4 border-b ${designMode === 'modern' ? 'bg-blue-50/50 border-slate-200' : 'bg-blue-600/5 border-white/5'}`}>
                  <div className="flex items-center justify-between mb-3">
                    <h3 className={`text-[10px] font-bold uppercase tracking-wider flex items-center gap-2 ${designMode === 'modern' ? 'text-blue-600' : 'text-blue-400'}`}>
                      <Send size={10} /> Persona Presets
                    </h3>
                    <button 
                      type="button" onClick={() => setShowTemplates(!showTemplates)}
                      className={`text-xs transition-colors underline decoration-dotted ${designMode === 'modern' ? 'text-blue-600 hover:text-blue-800' : 'text-blue-400/70 hover:text-white'}`}
                    >
                      {showTemplates ? 'Hide' : 'Browse templates'}
                    </button>
                  </div>
                  {showTemplates && (
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-3 animate-in fade-in slide-in-from-top-2">
                      {templates.map((tpl) => (
                        <button key={tpl.id} type="button" onClick={() => applyTemplate(tpl)} className={`text-left p-3 rounded-xl border transition-all group ${designMode === 'modern' ? 'bg-white border-slate-200 hover:border-blue-400 hover:shadow-md' : 'bg-slate-800/40 border-white/5 hover:border-blue-500/50 hover:bg-slate-800'}`}>
                          <div className={`text-xs font-bold transition-colors ${designMode === 'modern' ? 'text-slate-800 group-hover:text-blue-600' : 'text-white group-hover:text-blue-400'}`}>{tpl.name}</div>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              )}

              <form className="p-6 space-y-6">
                {error && <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-4 text-red-400 text-sm">{error}</div>}

                <div className="grid grid-cols-2 gap-6">
                  <div>
                    <label className={`block text-xs font-bold uppercase tracking-tighter mb-2 ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>Internal Name</label>
                    <input type="text" value={name} onChange={(e) => setName(e.target.value)} required maxLength={50} className={`w-full px-4 py-2.5 rounded-lg focus:ring-1 focus:ring-blue-500 outline-none transition-colors ${designMode === 'modern' ? 'bg-white border border-slate-300 text-slate-900 focus:border-blue-500 shadow-sm' : 'bg-slate-800 border border-slate-700 text-white'}`} placeholder="Support Bot" />
                  </div>
                </div>

                <div>
                  <label className={`block text-xs font-bold uppercase tracking-tighter mb-2 ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>Instructions (System Prompt)</label>
                  <div className="relative group">
                    <textarea
                      value={systemPrompt}
                      onChange={(e) => setSystemPrompt(e.target.value)}
                      rows={8}
                      maxLength={2000}
                      className={`w-full px-4 py-3 rounded-xl font-mono text-sm focus:ring-1 focus:ring-blue-500 outline-none transition-colors ${designMode === 'modern' ? 'bg-slate-50 border border-slate-300 text-slate-900 focus:border-blue-500 shadow-inner' : 'bg-slate-800 border border-slate-700 text-white'}`}
                      placeholder="You are an expert in..."
                    />
                    <div className="absolute top-2 right-2 flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                       <div className={`px-2 py-1 rounded text-[10px] border ${designMode === 'modern' ? 'bg-white border-slate-200 text-slate-500 shadow-sm' : 'bg-slate-900 border-white/10 text-slate-400'}`}>supports {'{{variables}}'}</div>
                    </div>
                  </div>
                </div>

                {/* LLM Selection — always visible */}
                <div className="grid grid-cols-2 gap-6">
                  <div>
                    <label className={`block text-xs font-bold uppercase tracking-tighter mb-2 ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>Engine Provider</label>
                    <select value={provider} onChange={(e) => setProvider(e.target.value)} className={`w-full px-4 py-2.5 rounded-lg outline-none transition-colors ${designMode === 'modern' ? 'bg-white border border-slate-300 text-slate-900 focus:ring-1 focus:ring-blue-500 focus:border-blue-500 shadow-sm' : 'bg-slate-800 border border-slate-700 text-white'}`}>
                      <option value="">Default Routing</option>
                      <option value="groq">Groq (Ultra Fast)</option>
                      <option value="openai">OpenAI (Standard)</option>
                      <option value="anthropic">Claude (Reasoning)</option>
                      <option value="mistral">Mistral AI</option>
                      <option value="ollama">Ollama</option>
                    </select>
                  </div>
                  <div>
                    <label className={`block text-xs font-bold uppercase tracking-tighter mb-2 ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>Specific Model</label>
                    <input type="text" value={modelName} onChange={(e) => setModelName(e.target.value)} className={`w-full px-4 py-2.5 rounded-lg focus:ring-1 focus:ring-blue-500 outline-none transition-colors ${designMode === 'modern' ? 'bg-white border border-slate-300 text-slate-900 focus:border-blue-500 shadow-sm' : 'bg-slate-800 border border-slate-700 text-white'}`} placeholder="gpt-4o / llama3-70b" />
                  </div>
                </div>

                {/* API Key — stealth-gated */}
                {!isStealthMode && (
                  <div className="grid grid-cols-2 gap-6">
                    <div>
                      <label className={`block text-xs font-bold uppercase tracking-tighter mb-2 ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>Access Key (Optional)</label>
                      <input type="password" value={apiKey} onChange={(e) => setApiKey(e.target.value)} className={`w-full px-4 py-2.5 rounded-lg focus:ring-1 focus:ring-blue-500 outline-none transition-colors ${designMode === 'modern' ? 'bg-white border border-slate-300 text-slate-900 focus:border-blue-500 shadow-sm' : 'bg-slate-800 border border-slate-700 text-white'}`} placeholder="sk-..." />
                    </div>
                  </div>
                )}

                <div className={`pt-4 border-t space-y-4 ${designMode === 'modern' ? 'border-slate-200' : 'border-white/5'}`}>
                  <div className={`flex items-center justify-between p-4 rounded-xl border ${designMode === 'modern' ? 'bg-slate-50 border-slate-200' : 'bg-slate-800/50 border-white/5'}`}>
                    <div>
                      <div className={`text-sm font-bold flex items-center gap-2 ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>
                        <Users size={16} className="text-blue-500" /> Public Chat Widget
                      </div>
                      <p className={`text-[10px] mt-1 ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-500'}`}>Allow this bot to be embedded in external websites without authentication.</p>
                    </div>
                    <button
                      type="button"
                      onClick={() => setIsPublic(!isPublic)}
                      className={`w-12 h-6 rounded-full transition-all relative ${isPublic ? 'bg-blue-600' : designMode === 'modern' ? 'bg-slate-300' : 'bg-slate-700'}`}
                    >
                      <div className={`absolute top-1 w-4 h-4 rounded-full bg-white transition-all shadow-sm ${isPublic ? 'left-7' : 'left-1'}`} />
                    </button>
                  </div>

                  <div className={`flex items-center justify-between p-4 rounded-xl border ${designMode === 'modern' ? 'bg-slate-50 border-slate-200' : 'bg-slate-800/50 border-white/5'}`}>
                    <div>
                      <div className={`text-sm font-bold flex items-center gap-2 ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>
                        <Users size={16} className="text-blue-500" /> Real-time Barge-in (Voice)
                      </div>
                      <p className={`text-[10px] mt-1 ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-500'}`}>Allow users to interrupt the assistant while it is speaking.</p>
                    </div>
                    <button
                      type="button"
                      onClick={() => setVoiceBargeInEnabled(!voiceBargeInEnabled)}
                      className={`w-12 h-6 rounded-full transition-all relative ${voiceBargeInEnabled ? 'bg-blue-600' : designMode === 'modern' ? 'bg-slate-300' : 'bg-slate-700'}`}
                    >
                      <div className={`absolute top-1 w-4 h-4 rounded-full bg-white transition-all shadow-sm ${voiceBargeInEnabled ? 'left-7' : 'left-1'}`} />
                    </button>
                  </div>

                  {isPublic && (
                    <div className="animate-in fade-in slide-in-from-top-2 space-y-4">
                      <div>
                        <label className={`block text-xs font-bold uppercase tracking-tighter mb-2 ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>Allowed Origins (CORS)</label>
                        <input 
                          type="text" 
                          value={allowedOrigins} 
                          onChange={(e) => setAllowedOrigins(e.target.value)} 
                          className={`w-full px-4 py-2.5 rounded-lg focus:ring-1 focus:ring-blue-500 outline-none transition-colors ${designMode === 'modern' ? 'bg-white border border-slate-300 text-slate-900 focus:border-blue-500 shadow-sm' : 'bg-slate-800 border border-slate-700 text-white'}`} 
                          placeholder="https://example.com, https://app.vocalis.io" 
                        />
                        <p className={`text-[9px] mt-1.5 leading-relaxed ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-500'}`}>
                          Comma-separated list of domains allowed to host the widget. Use <span className={`${designMode === 'modern' ? 'text-blue-600' : 'text-blue-400'} font-mono`}>*</span> for all (not recommended for production).
                        </p>
                      </div>

                      <div className={`rounded-xl p-5 border ${designMode === 'modern' ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-800/80 border-white/10'}`}>
                        <div className="mb-4">
                          <h4 className={`text-sm font-bold flex items-center gap-2 ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>
                            🚀 Easy Installation
                          </h4>
                          <p className={`text-[11px] mt-1.5 leading-relaxed ${designMode === 'modern' ? 'text-slate-600' : 'text-slate-400'}`}>
                            Copy the snippet below and paste it anywhere into your website's HTML builder (like WordPress, Wix, Webflow, or custom code). The chat bubble will appear automatically!
                          </p>
                        </div>

                        <div className="relative group/code mb-4">
                          <pre className={`text-[11px] font-mono p-4 rounded-xl border overflow-x-auto whitespace-pre-wrap ${designMode === 'modern' ? 'bg-slate-50 text-blue-700 border-slate-200 shadow-inner' : 'bg-slate-950 text-blue-300 border-white/5'}`}>
{`<!-- Vocalis Widget -->
<script 
  src="${mounted ? window.location.origin.replace('3000', '8003') : ''}/static/widget.js" 
  data-bot-id="${botId}" 
  data-base-url="${mounted ? window.location.origin.replace('3000', '8003') : ''}">
</script>`}
                          </pre>
                          <button 
                            type="button"
                            onClick={() => {
                              const origin = typeof window !== 'undefined' ? window.location.origin.replace('3000', '8003') : '';
                              const code = `<!-- Vocalis Widget -->\n<script \n  src="${origin}/static/widget.js" \n  data-bot-id="${botId}" \n  data-base-url="${origin}">\n</script>`;
                              navigator.clipboard.writeText(code);
                            }}
                            className="absolute top-3 right-3 px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white text-[10px] font-bold rounded-lg opacity-0 group-hover/code:opacity-100 transition-all shadow-md flex items-center gap-1"
                          >
                            <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2v-1M8 5a2 2 0 002 2h2a2 2 0 002-2M8 5a2 2 0 012-2h2a2 2 0 012 2m0 0h2a2 2 0 012 2v3m2 4H10m0 0l3-3m-3 3l3 3" /></svg> Copy Code
                          </button>
                        </div>

                        <div className="flex items-center gap-4 text-[10px] font-medium">
                          <div className={`flex items-center gap-1.5 ${designMode === 'modern' ? 'text-slate-600' : 'text-slate-400'}`}>
                            <span className="w-4 h-4 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center font-bold tracking-tighter">1</span> Copy above
                          </div>
                          <div className={`flex items-center gap-1.5 ${designMode === 'modern' ? 'text-slate-600' : 'text-slate-400'}`}>
                            <span className="w-4 h-4 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center font-bold tracking-tighter">2</span> Paste in website
                          </div>
                          <div className={`flex items-center gap-1.5 ${designMode === 'modern' ? 'text-green-600' : 'text-green-400'}`}>
                            <span className="w-4 h-4 rounded-full bg-green-100 text-green-600 flex items-center justify-center font-bold tracking-tighter">✓</span> You're live!
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </form>
            </>
          ) : activeTab === 'history' ? (
            <div className="p-6 space-y-4">
               {history.length === 0 ? (
                 <div className="text-center py-20 text-slate-500">No prompt history found.</div>
               ) : (
                 history.map((h) => (
                   <div key={h.id} className={`p-5 rounded-2xl border transition-all ${h.is_published ? designMode === 'modern' ? 'bg-blue-50/50 border-blue-200' : 'bg-blue-600/10 border-blue-500/30' : designMode === 'modern' ? 'bg-white border-slate-200 shadow-sm' : 'bg-white/5 border-white/10'}`}>
                     <div className="flex items-center justify-between mb-4">
                       <div className="flex items-center gap-3">
                         <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${h.is_published ? 'bg-blue-600 text-white' : designMode === 'modern' ? 'bg-slate-100 text-slate-500' : 'bg-slate-800 text-slate-400'}`}>
                           <History size={16} />
                         </div>
                         <div>
                           <div className={`text-sm font-bold flex items-center gap-2 ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>
                             Version {h.id} {h.is_published && <span className="bg-blue-500 text-[8px] uppercase px-1.5 py-0.5 rounded text-white flex items-center gap-1"><ShieldCheck size={8} /> Production</span>}
                           </div>
                           <div className="text-[10px] text-slate-500">{new Date(h.created_at).toLocaleString()}</div>
                         </div>
                       </div>
                       <div className="flex gap-2">
                         <button onClick={() => handleRestore(h.prompt_text)} className={`text-xs font-bold px-3 py-1.5 rounded-lg border transition-all ${designMode === 'modern' ? 'text-slate-600 hover:text-slate-900 border-slate-200 hover:bg-slate-50' : 'text-slate-400 hover:text-white border-white/10 hover:bg-white/5'}`}>Restore as Draft</button>
                         {!h.is_published && (
                           <button onClick={() => handlePublish(h.id)} className={`text-xs font-bold px-3 py-1.5 rounded-lg border transition-all ${designMode === 'modern' ? 'text-blue-600 hover:text-white border-blue-200 hover:bg-blue-500' : 'text-blue-400 hover:text-white border-blue-500/20 hover:bg-blue-500'}`}>Publish Live</button>
                         )}
                       </div>
                     </div>
                     <pre className={`text-[10px] font-mono p-3 rounded-lg overflow-hidden line-clamp-3 italic ${designMode === 'modern' ? 'text-slate-600 bg-slate-50 border border-slate-100' : 'text-slate-400 bg-black/30'}`}>
                       {h.prompt_text}
                     </pre>
                   </div>
                 ))
               )}
            </div>
          ) : activeTab === 'abtest' ? (
            /* A/B Testing Tab (Phase 105) */
            <div className="p-6 space-y-6 overflow-y-auto">
              <div className={`p-4 rounded-xl border ${designMode === 'modern' ? 'bg-indigo-50 border-indigo-100' : 'bg-indigo-600/10 border-indigo-500/20'}`}>
                <h3 className={`text-sm font-bold flex items-center gap-2 mb-2 ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>
                  <span className="w-2 h-2 rounded-full bg-indigo-500" /> Automated A/B Prompt Testing
                </h3>
                <p className={`text-xs ${designMode === 'modern' ? 'text-slate-600' : 'text-slate-400'}`}>
                  Compare two different system prompts side-by-side. New conversations will be split between Variant A and Variant B.
                </p>
              </div>

              <div className="flex items-center justify-between p-4 bg-slate-800/20 rounded-xl border border-white/5">
                <div>
                  <div className="text-sm font-bold text-white">Enable A/B Testing</div>
                  <div className="text-[10px] text-slate-500 mt-1">When enabled, traffic will be split based on the ratio below.</div>
                </div>
                <button 
                  type="button"
                  onClick={(e) => { e.stopPropagation(); setAbTestEnabled(!abTestEnabled); }}
                  className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${abTestEnabled ? 'bg-blue-600' : 'bg-slate-700'}`}
                >
                  <span className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${abTestEnabled ? 'translate-x-6' : 'translate-x-1'}`} />
                </button>
              </div>

              {abTestEnabled && (
                <div className="grid grid-cols-2 gap-4 animate-in fade-in duration-300">
                  <div className="space-y-2">
                    <label className="text-[10px] font-black uppercase tracking-widest text-slate-500">Variant A (Prompt Version)</label>
                    <select 
                      value={variantAId || ''} 
                      onChange={(e) => { e.stopPropagation(); setVariantAId(e.target.value ? Number(e.target.value) : ''); }}
                      className={`w-full p-2.5 rounded-xl text-sm outline-none ${designMode === 'modern' ? 'bg-white border border-slate-300 text-slate-900' : 'bg-slate-800 border border-slate-700 text-white'}`}
                    >
                      <option value="">Select version...</option>
                      {history.map(h => (
                        <option key={h.id} value={h.id}>{h.version_label || `Version ${h.id}`} ({new Date(h.created_at).toLocaleDateString()})</option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-2">
                    <label className="text-[10px] font-black uppercase tracking-widest text-slate-500">Variant B (Prompt Version)</label>
                    <select 
                      value={variantBId || ''} 
                      onChange={(e) => { e.stopPropagation(); setVariantBId(e.target.value ? Number(e.target.value) : ''); }}
                      className={`w-full p-2.5 rounded-xl text-sm outline-none ${designMode === 'modern' ? 'bg-white border border-slate-300 text-slate-900' : 'bg-slate-800 border border-slate-700 text-white'}`}
                    >
                      <option value="">Select version...</option>
                      {history.map(h => (
                        <option key={h.id} value={h.id}>{h.version_label || `Version ${h.id}`} ({new Date(h.created_at).toLocaleDateString()})</option>
                      ))}
                    </select>
                  </div>
                  <div className="col-span-2 space-y-2">
                    <div className="flex justify-between text-[10px] font-black uppercase tracking-widest text-slate-500">
                      <span>Traffic Split</span>
                      <span>{Math.round(variantSplit * 100)}% Variant A / {Math.round((1 - variantSplit) * 100)}% Variant B</span>
                    </div>
                    <input 
                      type="range" 
                      min="0" 
                      max="1" 
                      step="0.1" 
                      value={variantSplit} 
                      onChange={(e) => setVariantSplit(parseFloat(e.target.value))}
                      className="w-full h-1.5 bg-slate-700 rounded-lg appearance-none cursor-pointer accent-blue-500"
                    />
                  </div>
                </div>
              )}

              {/* Analytics Section */}
              <div className="pt-4 border-t border-white/5">
                <button 
                  type="button"
                  onClick={async (e) => {
                    e.stopPropagation();
                    setLoadingMetrics(true);
                    try {
                      const res = await fetchWithAuth(`/api/proxy/api/tenant/analytics/ab-test/${botId}`);
                      if (res.ok) {
                        const data = await res.json();
                        setAbMetrics(data);
                      }
                    } catch (e) {
                      console.error("Analytics fetch failed", e);
                    } finally { setLoadingMetrics(false); }
                  }}
                  className={`text-[10px] font-bold uppercase tracking-widest px-4 py-2 rounded-lg border transition-all ${designMode === 'modern' ? 'bg-white border-slate-200 text-slate-600' : 'bg-slate-800 border-white/10 text-slate-400 hover:text-white'}`}
                >
                  {loadingMetrics ? 'Calculating Performance...' : 'Load Side-by-Side Analytics'}
                </button>

                {abMetrics && abMetrics.variants && (
                  <div className="mt-6 grid grid-cols-2 gap-4 animate-in slide-in-from-bottom-4 duration-500">
                    {abMetrics.variants.map((v: any, idx: number) => (
                      <div key={v.variant_id} className={`p-4 rounded-xl border ${designMode === 'modern' ? 'bg-slate-50 border-slate-200' : 'bg-slate-800/40 border-white/5'}`}>
                        <div className="text-[10px] font-black uppercase text-blue-400 mb-2">Variant {idx === 0 ? 'A' : 'B'}</div>
                        <div className="text-xs font-bold text-white mb-4 truncate">{v.label}</div>
                        
                        <div className="space-y-3">
                          <div className="flex justify-between items-center">
                            <span className="text-[10px] text-slate-500">Avg. Rating</span>
                            <span className="text-sm font-bold text-green-400">{v.avg_rating || '0.0'}/5.0</span>
                          </div>
                          <div className="flex justify-between items-center">
                            <span className="text-[10px] text-slate-500">Latency (TTFT)</span>
                            <span className="text-sm font-bold text-blue-400">{v.avg_ttft_ms || '0'}ms</span>
                          </div>
                          <div className="flex justify-between items-center">
                            <span className="text-[10px] text-slate-500">Sessions</span>
                            <span className="text-sm font-bold text-slate-300">{v.conversation_count}</span>
                          </div>
                        </div>

                        {/* Visual Sentiment indicator */}
                        <div className="mt-4 pt-4 border-t border-white/5">
                          <div className="text-[10px] text-slate-500 mb-2 uppercase tracking-widest font-bold">Sentiment Split</div>
                          <div className="flex h-1.5 w-full rounded-full overflow-hidden bg-slate-900">
                            {v.sentiment.Satisfied > 0 && <div className="bg-green-500 h-full" style={{ width: `${(v.sentiment.Satisfied/v.conversation_count)*100}%` }} />}
                            {v.sentiment.Neutral > 0 && <div className="bg-yellow-500 h-full" style={{ width: `${(v.sentiment.Neutral/v.conversation_count)*100}%` }} />}
                            {v.sentiment.Frustrated > 0 && <div className="bg-red-500 h-full" style={{ width: `${(v.sentiment.Frustrated/v.conversation_count)*100}%` }} />}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ) : (
            /* Permissions Tab (Priya Goal #1) */
            <div className="p-6 space-y-6">
              <div className={`p-4 rounded-xl border ${designMode === 'modern' ? 'bg-blue-50 border-blue-100' : 'bg-blue-600/10 border-blue-500/20'}`}>
                <h3 className={`text-sm font-bold flex items-center gap-2 mb-2 ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>
                  <Users size={16} className="text-blue-500" /> Granular Access Control
                </h3>
                <p className={`text-xs ${designMode === 'modern' ? 'text-slate-600' : 'text-slate-400'}`}>Manage which users in your tenant can access, edit, or view this specific assistant.</p>
              </div>

              {/* Add User Section */}
              <div className="relative">
                <div className="flex gap-2">
                  <div className="relative flex-1">
                    <Search className={`absolute left-3 top-1/2 -translate-y-1/2 ${designMode === 'modern' ? 'text-slate-400' : 'text-slate-500'}`} size={16} />
                    <input 
                      type="text" 
                      value={userSearch}
                      onChange={(e) => handleUserSearch(e.target.value)}
                      placeholder="Search users by name or email..."
                      className={`w-full pl-10 pr-4 py-2.5 rounded-xl text-sm outline-none focus:ring-1 focus:ring-blue-500 transition-colors ${designMode === 'modern' ? 'bg-white border border-slate-300 text-slate-900 focus:border-blue-500 shadow-sm' : 'bg-slate-800 border border-slate-700 text-white'}`}
                    />
                  </div>
                </div>

                {/* Invite Success Banner */}
                {inviteResult && (
                  <div className="mt-4 p-4 bg-green-500/10 border border-green-500/20 rounded-2xl flex flex-col gap-2 animate-in slide-in-from-top-4 duration-300">
                    <div className="flex items-center justify-between">
                      <div className="text-sm font-bold text-green-400 flex items-center gap-2">
                        <CheckCircle2 size={16} /> User Invited Successfully!
                      </div>
                      <button onClick={() => setInviteResult(null)} className="text-slate-500 hover:text-white"><X size={14} /></button>
                    </div>
                    <p className="text-[10px] text-slate-400">Share this temporary password with <span className="text-white font-medium">{inviteResult.email}</span>:</p>
                    <div className="bg-slate-950 p-2 rounded-lg border border-white/5 flex items-center justify-between">
                      <code className="text-blue-400 font-mono text-sm">{inviteResult.pass}</code>
                      <button 
                        onClick={() => {
                          navigator.clipboard.writeText(inviteResult.pass);
                          // Optional: Show a "Copied" toast
                        }}
                        className="text-[10px] bg-blue-600/20 text-blue-400 px-2 py-1 rounded hover:bg-blue-600 hover:text-white transition-all font-bold"
                      >
                        Copy
                      </button>
                    </div>
                  </div>
                )}

                {/* Search Results Dropdown */}
                {(searchResults.length > 0 || (userSearch.includes('@') && !searchLoading)) && (
                  <div className="absolute top-full left-0 right-0 mt-2 bg-slate-800 border border-white/10 rounded-xl shadow-2xl z-20 overflow-hidden py-1">
                    {searchResults.length > 0 ? (
                      searchResults.map(u => (
                        <div key={u.id} className="px-4 py-3 hover:bg-white/5 flex items-center justify-between group">
                          <div>
                            <div className="text-sm font-bold text-white">{u.name}</div>
                            <div className="text-[10px] text-slate-500">{u.email} • {u.department || 'No Dept'}</div>
                          </div>
                          <div className="flex gap-1">
                            {['viewer', 'editor', 'owner'].map(role => (
                              <button 
                                key={role}
                                onClick={() => grantPermission(u.id, role)}
                                className="px-2 py-1 rounded bg-blue-600/20 text-blue-400 text-[10px] font-bold hover:bg-blue-600 hover:text-white transition-all capitalize"
                              >
                                + {role}
                              </button>
                            ))}
                          </div>
                        </div>
                      ))
                    ) : (
                      <div className="px-4 py-3 flex items-center justify-between group">
                        <div>
                          <div className="text-sm font-bold text-white">Invite New User</div>
                          <div className="text-[10px] text-slate-500">{userSearch} (Not in tenant)</div>
                        </div>
                        <div className="flex gap-1">
                          {['viewer', 'editor', 'owner'].map(role => (
                            <button 
                              key={role}
                              onClick={() => handleInvite(userSearch, role)}
                              className="px-2 py-1 rounded bg-green-600/20 text-green-400 text-[10px] font-bold hover:bg-green-600 hover:text-white transition-all capitalize"
                            >
                              Invite as {role}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}
                {searchLoading && <div className={`absolute top-full left-0 right-0 mt-2 p-4 text-center text-xs rounded-xl shadow-lg border ${designMode === 'modern' ? 'bg-white text-slate-500 border-slate-200' : 'bg-slate-800 text-slate-500 border-white/10'}`}>Searching...</div>}
              </div>

              {/* Current Permissions List */}
              <div className="space-y-3">
                <h4 className="text-xs font-bold text-slate-500 uppercase tracking-widest pl-1">Authorized Users</h4>
                {permissions.length === 0 ? (
                  <div className={`text-center py-12 rounded-2xl border border-dashed text-xs italic ${designMode === 'modern' ? 'bg-slate-50 border-slate-200 text-slate-500' : 'bg-white/5 border-white/10 text-slate-500'}`}>
                    No explicit permissions set. Only admins can access.
                  </div>
                ) : (
                  permissions.map(p => (
                    <div key={p.id} className={`p-4 rounded-2xl flex items-center justify-between group transition-all border ${designMode === 'modern' ? 'bg-white border-slate-200 hover:bg-slate-50 shadow-sm' : 'bg-white/5 border-white/10 hover:bg-white/10'}`}>
                      <div className="flex items-center gap-3">
                        <div className={`w-10 h-10 rounded-full flex items-center justify-center font-bold text-sm border ${designMode === 'modern' ? 'bg-blue-50 text-blue-600 border-blue-100' : 'bg-blue-600/20 text-blue-400 border-blue-500/20'}`}>
                          {(p.user_name || p.user_email || "?").charAt(0).toUpperCase()}
                        </div>
                        <div>
                          <div className={`text-sm font-bold flex items-center gap-2 ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>
                             {p.user_name || 'New User'} 
                             <span className="px-2 py-0.5 rounded-full bg-blue-600 text-[9px] uppercase font-black text-white">{p.role}</span>
                          </div>
                          <div className={`text-[10px] ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>{p.user_email}</div>
                          <div className="text-[9px] text-slate-500">Access granted on {new Date(p.created_at).toLocaleDateString()}</div>
                        </div>
                      </div>
                      <button 
                        onClick={() => revokePermission(p.id)}
                        className={`p-2 rounded-lg opacity-0 group-hover:opacity-100 transition-all ${designMode === 'modern' ? 'text-red-500 hover:bg-red-50' : 'text-red-400 hover:bg-red-400/10'}`}
                      >
                        <Trash2 size={16} />
                      </button>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        {/* Footer Actions */}
        <div className={`p-6 border-t flex items-center justify-between shrink-0 ${designMode === 'modern' ? 'border-slate-200 bg-slate-50/50' : 'border-white/10 bg-slate-900/50'}`}>
          <button type="button" onClick={onClose} className={`text-sm font-bold transition-colors ${designMode === 'modern' ? 'text-slate-500 hover:text-slate-900' : 'text-slate-500 hover:text-slate-300'}`}>Discard Changes</button>
          <div className="flex gap-3">
            <button 
              onClick={(e) => handleSubmit(e, false)} 
              disabled={loading}
              className={`px-6 py-2.5 rounded-xl border transition-all text-sm font-bold disabled:opacity-50 ${designMode === 'modern' ? 'border-slate-300 text-slate-600 hover:bg-slate-100 hover:text-slate-900' : 'border-slate-700 text-slate-300 hover:bg-slate-800'}`}
            >
              Save Draft
            </button>
            <button 
              onClick={(e) => handleSubmit(e, true)} 
              disabled={loading}
              className="px-6 py-2.5 rounded-xl bg-blue-600 text-white hover:bg-blue-500 shadow-lg shadow-blue-900/20 transition-all text-sm font-bold disabled:opacity-50 flex items-center gap-2"
            >
              {loading ? 'Publishing...' : <><ShieldCheck size={16} /> Save & Publish</>}
            </button>
          </div>
        </div>
      </div>
    </div>

      <ConfirmModal
        isOpen={!!revokePermId}
        title="Revoke Access?"
        message="This user will immediately lose access to this assistant."
        confirmLabel="Revoke Access"
        variant="warning"
        onConfirm={confirmRevokePermission}
        onCancel={() => setRevokePermId(null)}
      />
    </>
  );
}
