"use client";
import { useState, useEffect } from 'react';
import { X, ShieldCheck, Zap, Info, Loader2, Save, Send, RefreshCw, Copy, Check } from 'lucide-react';
import { fetchWithAuth } from '@/lib/api';
import { useDesignSystem } from '../app/context/DesignSystemContext';

interface ConnectorModalProps {
  type: string;
  name: string;
  onClose: () => void;
}

export default function ConnectorModal({ type, name, onClose }: ConnectorModalProps) {
  const { designMode } = useDesignSystem();
  const [config, setConfig] = useState<any>({});
  const [loading, setLoading] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [bots, setBots] = useState<any[]>([]);

  useEffect(() => {
    // Load assistants to attach connector to
    const loadBots = async () => {
      try {
        const resp = await fetchWithAuth('/api/proxy/api/bots');
        if (resp.ok) {
          setBots(await resp.json());
        }
      } catch (e) {
        console.error("Failed to load bots", e);
      }
    };
    loadBots();
  }, []);

  const handleSync = async (e: React.FormEvent) => {
    e.preventDefault();
    setSyncing(true);
    setError('');
    setSuccess('');

    try {
      const resp = await fetchWithAuth(`/api/proxy/api/connectors/sync/${type}`, {
        method: 'POST',
        body: JSON.stringify(config)
      });

      if (resp.ok) {
        setSuccess('Sync started successfully! Check your Knowledge Base for updates.');
      } else {
        const data = await resp.json();
        setError(data.detail || 'Failed to trigger sync');
      }
    } catch (err) {
      setError('Network error. Please try again.');
    } finally {
      setSyncing(false);
    }
  };

  const handleGoogleAuth = async () => {
    if (!config.assistant_id) {
      setError('Please select a target assistant first.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const resp = await fetchWithAuth(`/api/proxy/api/connectors/google/authorize?bot_id=${config.assistant_id}&connector_type=${type}`);
      if (resp.ok) {
        const { authorization_url } = await resp.json();
        window.location.href = authorization_url;
      } else {
        const errData = await resp.json().catch(() => ({}));
        setError(errData.detail || 'Failed to initialize Google login.');
      }
    } catch (err) {
      setError('Network error. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const updateConfig = (field: string, val: any) => {
    setConfig({ ...config, [field]: val });
  };

  return (
    <div className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4 backdrop-blur-sm" onClick={onClose}>
      <div 
        className={`rounded-2xl shadow-2xl max-w-lg w-full overflow-hidden border flex flex-col transition-all duration-300 transform scale-100 ${
          designMode === 'modern' ? 'bg-white border-slate-200' : 'bg-slate-900 border-white/10'
        }`}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className={`p-6 border-b flex items-center justify-between ${
          designMode === 'modern' ? 'bg-slate-50 border-slate-200' : 'border-white/5'
        }`}>
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-blue-500 flex items-center justify-center text-white text-xl">
              {type === 'notion' ? '📝' : type === 'jira' ? '🟦' : '☁️'}
            </div>
            <div>
              <h2 className="text-xl font-bold">Configure {name}</h2>
              <p className="text-[10px] text-body-muted uppercase tracking-widest font-bold">Enterprise Connector</p>
            </div>
          </div>
          <button onClick={onClose} className="p-2 hover:bg-white/10 rounded-lg transition-colors">
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSync} className="p-6 space-y-5">
          {error && <div className="bg-red-500/10 border border-red-500/20 rounded-xl p-4 text-red-500 text-xs font-medium">{error}</div>}
          {success && <div className="bg-emerald-500/10 border border-emerald-500/20 rounded-xl p-4 text-emerald-500 text-xs font-medium">{success}</div>}

          <div className="space-y-4">
            <div>
              <label className="label-text mb-2 block">Target Assistant</label>
              <select 
                required
                className="input-field"
                value={config.assistant_id || ''}
                onChange={(e) => updateConfig('assistant_id', e.target.value)}
              >
                <option value="">Select an assistant...</option>
                {bots.map(b => (
                  <option key={b.id} value={b.id}>{b.name}</option>
                ))}
              </select>
            </div>

            {/* Notion Specific Fields */}
            {type === 'notion' && (
              <>
                <div>
                  <label className="label-text mb-2 block">Integration Token (API Secret)</label>
                  <input 
                    type="password" 
                    placeholder="secret_xxxxxxxxxxx"
                    required
                    className="input-field"
                    value={config.notion_api_key || ''}
                    onChange={(e) => updateConfig('notion_api_key', e.target.value)}
                  />
                </div>
                <div>
                  <label className="label-text mb-2 block">Database or Page ID</label>
                  <input 
                    type="text" 
                    placeholder="32-char hex string"
                    required
                    className="input-field"
                    value={config.page_id || ''}
                    onChange={(e) => updateConfig('page_id', e.target.value)}
                  />
                </div>
              </>
            )}

            {/* Jira Specific Fields */}
            {type === 'jira' && (
              <>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="label-text mb-2 block">Domain</label>
                    <input 
                      type="text" 
                      placeholder="your-company.atlassian.net"
                      required
                      className="input-field"
                      value={config.jira_domain || ''}
                      onChange={(e) => updateConfig('jira_domain', e.target.value)}
                    />
                  </div>
                  <div>
                    <label className="label-text mb-2 block">Email</label>
                    <input 
                      type="email" 
                      placeholder="user@example.com"
                      required
                      className="input-field"
                      value={config.jira_email || ''}
                      onChange={(e) => updateConfig('jira_email', e.target.value)}
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="label-text mb-2 block">API Token</label>
                    <input 
                      type="password" 
                      required
                      className="input-field"
                      value={config.jira_api_key || ''}
                      onChange={(e) => updateConfig('jira_api_key', e.target.value)}
                    />
                  </div>
                  <div>
                    <label className="label-text mb-2 block">Project Key (Optional)</label>
                    <input 
                      type="text" 
                      placeholder="PROJ"
                      className="input-field"
                      value={config.project_key || ''}
                      onChange={(e) => updateConfig('project_key', e.target.value)}
                    />
                  </div>
                </div>
              </>
            )}

            {/* Salesforce Specific Fields */}
            {type === 'salesforce' && (
              <>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="label-text mb-2 block">Instance URL</label>
                    <input 
                      type="text" 
                      placeholder="https://xxx.my.salesforce.com"
                      required
                      className="input-field"
                      value={config.instance_url || ''}
                      onChange={(e) => updateConfig('instance_url', e.target.value)}
                    />
                  </div>
                  <div>
                    <label className="label-text mb-2 block">Refresh Token</label>
                    <input 
                      type="password" 
                      required
                      className="input-field"
                      value={config.refresh_token || ''}
                      onChange={(e) => updateConfig('refresh_token', e.target.value)}
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-4">
                   <div>
                    <label className="label-text mb-2 block">Client ID</label>
                    <input 
                      type="text" 
                      required
                      className="input-field"
                      value={config.client_id || ''}
                      onChange={(e) => updateConfig('client_id', e.target.value)}
                    />
                  </div>
                  <div>
                    <label className="label-text mb-2 block">Client Secret</label>
                    <input 
                      type="password" 
                      required
                      className="input-field"
                      value={config.client_secret || ''}
                      onChange={(e) => updateConfig('client_secret', e.target.value)}
                    />
                  </div>
                </div>
              </>
            )}

            {/* Slack Specific Fields */}
            {type === 'slack' && (
              <div>
                <label className="label-text mb-2 block">Bot User OAuth Token</label>
                <input 
                  type="password" 
                  placeholder="xoxb-xxxxxxxxxxxx-xxxxxxxxxxxx"
                  required
                  className="input-field"
                  value={config.slack_token || ''}
                  onChange={(e) => updateConfig('slack_token', e.target.value)}
                />
              </div>
            )}

            {/* Teams Specific Fields */}
            {type === 'teams' && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                   <div>
                    <label className="label-text mb-2 block">Tenant ID</label>
                    <input type="text" required className="input-field" value={config.tenant_id || ''} onChange={(e) => updateConfig('tenant_id', e.target.value)} />
                  </div>
                  <div>
                    <label className="label-text mb-2 block">Client ID</label>
                    <input type="text" required className="input-field" value={config.client_id || ''} onChange={(e) => updateConfig('client_id', e.target.value)} />
                  </div>
                </div>
                <div>
                  <label className="label-text mb-2 block">Client Secret</label>
                  <input type="password" required className="input-field" value={config.client_secret || ''} onChange={(e) => updateConfig('client_secret', e.target.value)} />
                </div>
              </div>
            )}

            {/* WhatsApp Specific Fields */}
            {type === 'whatsapp' && (
              <div className="space-y-4">
                <div>
                  <label className="label-text mb-2 block">Phone Number ID</label>
                  <input type="text" placeholder="10xxxxxxxxxxxxx" required className="input-field" value={config.phone_number_id || ''} onChange={(e) => updateConfig('phone_number_id', e.target.value)} />
                </div>
                <div>
                  <label className="label-text mb-2 block">Access Token</label>
                  <input type="password" required className="input-field" value={config.whatsapp_token || ''} onChange={(e) => updateConfig('whatsapp_token', e.target.value)} />
                </div>
              </div>
            )}

            {/* Google Drive Specific Fields */}
            {type === 'gdrive' && (
              <div className="space-y-4">
                <button 
                  type="button"
                  onClick={handleGoogleAuth}
                  disabled={loading}
                  className={`w-full flex items-center justify-center gap-3 p-4 rounded-xl border font-bold transition-all ${
                    designMode === 'modern' ? 'bg-white hover:bg-slate-50 border-slate-200' : 'bg-white/5 hover:bg-white/10 border-white/10'
                  }`}
                >
                  {loading ? <Loader2 className="animate-spin" size={20} /> : <img src="https://www.google.com/favicon.ico" className="w-5 h-5" alt="Google" />}
                  Sign in with Google
                </button>
                <div className="relative">
                  <div className="absolute inset-0 flex items-center"><div className="w-full border-t border-slate-200 opacity-20"></div></div>
                  <div className="relative flex justify-center text-[10px] uppercase font-bold text-body-muted"><span className="bg-slate-50 px-2">Or use manual JSON</span></div>
                </div>
                <div>
                  <label className="label-text mb-2 block">Service Account JSON (Optional)</label>
                  <textarea 
                    rows={4}
                    placeholder='{"type": "service_account", ...}'
                    className="input-field text-[10px] font-mono"
                    value={config.credentials_json || ''}
                    onChange={(e) => updateConfig('credentials_json', e.target.value)}
                  />
                </div>
              </div>
            )}

            {/* HubSpot Specific Fields */}
            {type === 'hubspot' && (
              <div>
                <label className="label-text mb-2 block">Private App Access Token</label>
                <input 
                  type="password" 
                  placeholder="pat-na1-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
                  required
                  className="input-field"
                  value={config.hubspot_token || ''}
                  onChange={(e) => updateConfig('hubspot_token', e.target.value)}
                />
              </div>
            )}

            {/* Gmail Specific Fields */}
            {type === 'gmail' && (
              <div className="space-y-4">
                <button 
                  type="button"
                  onClick={handleGoogleAuth}
                  disabled={loading}
                  className={`w-full flex items-center justify-center gap-3 p-4 rounded-xl border font-bold transition-all ${
                    designMode === 'modern' ? 'bg-white hover:bg-slate-50 border-slate-200' : 'bg-white/5 hover:bg-white/10 border-white/10'
                  }`}
                >
                  {loading ? <Loader2 className="animate-spin" size={20} /> : <img src="https://www.google.com/favicon.ico" className="w-5 h-5" alt="Google" />}
                  Connect Gmail via OAuth2
                </button>
                <div className="relative">
                  <div className="absolute inset-0 flex items-center"><div className="w-full border-t border-slate-200 opacity-20"></div></div>
                  <div className="relative flex justify-center text-[10px] uppercase font-bold text-body-muted"><span className="bg-slate-50 px-2">Or use manual JSON</span></div>
                </div>
                <div>
                  <label className="label-text mb-2 block">Gmail Labels to Index</label>
                  <input 
                    type="text" 
                    placeholder="Support, Client-Feedback"
                    className="input-field"
                    value={config.gmail_labels || ''}
                    onChange={(e) => updateConfig('gmail_labels', e.target.value)}
                  />
                </div>
                <div>
                  <label className="label-text mb-2 block">Service Account JSON</label>
                  <textarea 
                    rows={3}
                    placeholder='{"type": "service_account", ...}'
                    className="input-field text-[10px] font-mono"
                    value={config.credentials_json || ''}
                    onChange={(e) => updateConfig('credentials_json', e.target.value)}
                  />
                </div>
              </div>
            )}

            {/* Outlook Specific Fields */}
            {type === 'outlook' && (
              <div>
                <label className="label-text mb-2 block">Outlook Folders (e.g. Inbox/Support)</label>
                <input 
                  type="text" 
                  placeholder="Inbox/Support"
                  required
                  className="input-field"
                  value={config.outlook_folders || ''}
                  onChange={(e) => updateConfig('outlook_folders', e.target.value)}
                />
              </div>
            )}

            {/* Discord Specific Fields */}
            {type === 'discord' && (
              <div className="space-y-4">
                <div>
                  <label className="label-text mb-2 block">Bot Token</label>
                  <input 
                    type="password" 
                    required
                    className="input-field"
                    value={config.discord_token || ''}
                    onChange={(e) => updateConfig('discord_token', e.target.value)}
                  />
                </div>
                <div>
                  <label className="label-text mb-2 block">Channel IDs (Comma separated)</label>
                  <input 
                    type="text" 
                    placeholder="123456789, 987654321"
                    required
                    className="input-field"
                    value={config.discord_channels || ''}
                    onChange={(e) => updateConfig('discord_channels', e.target.value)}
                  />
                </div>
              </div>
            )}

            {/* Google Sheets Specific Fields */}
            {type === 'gsheets' && (
              <div className="space-y-4">
                <button 
                  type="button"
                  onClick={handleGoogleAuth}
                  disabled={loading}
                  className={`w-full flex items-center justify-center gap-3 p-4 rounded-xl border font-bold transition-all ${
                    designMode === 'modern' ? 'bg-white hover:bg-slate-50 border-slate-200' : 'bg-white/5 hover:bg-white/10 border-white/10'
                  }`}
                >
                  {loading ? <Loader2 className="animate-spin" size={20} /> : <img src="https://www.google.com/favicon.ico" className="w-5 h-5" alt="Google" />}
                  Connect Google Sheets
                </button>
                <div>
                  <label className="label-text mb-2 block">Spreadsheet ID</label>
                  <input 
                    type="text" 
                    placeholder="1abc123... (from URL)"
                    required
                    className="input-field"
                    value={config.spreadsheet_id || ''}
                    onChange={(e) => updateConfig('spreadsheet_id', e.target.value)}
                  />
                </div>
              </div>
            )}

            {/* Airtable Specific Fields */}
            {type === 'airtable' && (
              <div className="space-y-4">
                <div>
                  <label className="label-text mb-2 block">Personal Access Token (PAT)</label>
                  <input 
                    type="password" 
                    required
                    className="input-field"
                    value={config.airtable_token || ''}
                    onChange={(e) => updateConfig('airtable_token', e.target.value)}
                  />
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="label-text mb-2 block">Base ID</label>
                    <input type="text" required className="input-field" value={config.base_id || ''} onChange={(e) => updateConfig('base_id', e.target.value)} />
                  </div>
                  <div>
                    <label className="label-text mb-2 block">Table Name</label>
                    <input type="text" required className="input-field" value={config.table_name || ''} onChange={(e) => updateConfig('table_name', e.target.value)} />
                  </div>
                </div>
              </div>
            )}

            {/* Confluence Specific Fields */}
            {type === 'confluence' && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="label-text mb-2 block">Domain</label>
                    <input type="text" placeholder="your-domain.atlassian.net" required className="input-field" value={config.confluence_domain || ''} onChange={(e) => updateConfig('confluence_domain', e.target.value)} />
                  </div>
                  <div>
                    <label className="label-text mb-2 block">Space Key</label>
                    <input type="text" placeholder="STRAT" required className="input-field" value={config.space_key || ''} onChange={(e) => updateConfig('space_key', e.target.value)} />
                  </div>
                </div>
                <div>
                  <label className="label-text mb-2 block">Email</label>
                  <input type="email" required className="input-field" value={config.confluence_email || ''} onChange={(e) => updateConfig('confluence_email', e.target.value)} />
                </div>
                <div>
                  <label className="label-text mb-2 block">API Token</label>
                  <input type="password" required className="input-field" value={config.confluence_token || ''} onChange={(e) => updateConfig('confluence_token', e.target.value)} />
                </div>
              </div>
            )}

            {/* Trello Specific Fields */}
            {type === 'trello' && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="label-text mb-2 block">API Key</label>
                    <input type="text" required className="input-field" value={config.trello_key || ''} onChange={(e) => updateConfig('trello_key', e.target.value)} />
                  </div>
                  <div>
                    <label className="label-text mb-2 block">Board ID</label>
                    <input type="text" required className="input-field" value={config.board_id || ''} onChange={(e) => updateConfig('board_id', e.target.value)} />
                  </div>
                </div>
                <div>
                  <label className="label-text mb-2 block">API Token</label>
                  <input type="password" required className="input-field" value={config.trello_token || ''} onChange={(e) => updateConfig('trello_token', e.target.value)} />
                </div>
              </div>
            )}

            {/* Asana Specific Fields */}
            {type === 'asana' && (
              <div className="space-y-4">
                <div>
                  <label className="label-text mb-2 block">Personal Access Token</label>
                  <input type="password" required className="input-field" value={config.asana_token || ''} onChange={(e) => updateConfig('asana_token', e.target.value)} />
                </div>
                <div>
                  <label className="label-text mb-2 block">Project ID</label>
                  <input type="text" required className="input-field" value={config.project_id || ''} onChange={(e) => updateConfig('project_id', e.target.value)} />
                </div>
              </div>
            )}

            {/* Typeform & Google Forms Specific Fields */}
            {(type === 'typeform' || type === 'gforms') && (
              <div className="space-y-4">
                {type === 'typeform' && (
                  <div>
                    <label className="label-text mb-2 block">Personal Access Token</label>
                    <input type="password" required className="input-field" value={config.typeform_token || ''} onChange={(e) => updateConfig('typeform_token', e.target.value)} />
                  </div>
                )}
                <div>
                  <label className="label-text mb-2 block">Form ID</label>
                  <input type="text" placeholder="12345... (from URL)" required className="input-field" value={config.form_id || ''} onChange={(e) => updateConfig('form_id', e.target.value)} />
                </div>
              </div>
            )}

            {/* Zapier Specific Fields */}
            {type === 'zapier' && (
               <div className="space-y-4">
                <div className={`p-4 rounded-xl border ${designMode === 'modern' ? 'bg-orange-50 border-orange-100' : 'bg-orange-950/20 border-orange-500/20'}`}>
                  <p className="text-xs font-medium mb-3">Copy this Webhook URL to your Zapier "Webhooks by Zapier" action:</p>
                  <div className="flex gap-2">
                    <input 
                      readOnly 
                      className={`flex-1 text-[10px] p-2 rounded-lg border font-mono ${designMode === 'modern' ? 'bg-white' : 'bg-black/40 border-white/10'}`}
                      value={`https://api.vocalis.ai/v1/ingest/zapier/${config.assistant_id || 'ASSISTANT_ID'}`}
                    />
                    <button 
                      type="button"
                      onClick={() => {
                        navigator.clipboard.writeText(`https://api.vocalis.ai/v1/ingest/zapier/${config.assistant_id || 'ASSISTANT_ID'}`);
                        setCopied(true);
                        setTimeout(() => setCopied(false), 2000);
                      }}
                      className="p-2 bg-orange-500 text-white rounded-lg hover:bg-orange-600 transition-colors"
                    >
                      {copied ? <Check size={16} /> : <Copy size={16} />}
                    </button>
                  </div>
                </div>
                <div className="flex items-center gap-2 text-[10px] text-body-muted">
                  <Zap size={12} className="text-orange-500" />
                  <span>Zapier integrations use a "Push" model and do not require background sync.</span>
                </div>
              </div>
            )}
          </div>

          <div className={`p-4 rounded-xl border flex gap-3 ${
            designMode === 'modern' ? 'bg-blue-50/50 border-blue-100 text-blue-700' : 'bg-blue-900/10 border-blue-500/20 text-blue-400'
          }`}>
            <ShieldCheck size={24} className="shrink-0" />
            <p className="text-[10px] leading-relaxed">
              <strong>Security Protocol:</strong> Your credentials are used only for the initial sync handshake and are processed over an encrypted session. Access tokens are not stored in the vector layer.
            </p>
          </div>

          <div className="pt-4 flex gap-3">
            <button 
              type="button" 
              onClick={onClose}
              className={`flex-1 px-6 py-3 rounded-xl font-bold text-sm border transition-all ${
                designMode === 'modern' ? 'border-slate-200 hover:bg-slate-50' : 'border-white/10 hover:bg-white/5 text-slate-400'
              }`}
            >
              Cancel
            </button>
            <button 
              type="submit"
              disabled={syncing}
              className="flex-[2] btn-primary flex items-center justify-center gap-2"
            >
              {syncing ? (
                <>
                  <Loader2 size={18} className="animate-spin" /> Starting Sync...
                </>
              ) : (
                <>
                  <RefreshCw size={18} /> Sync Knowledge Base
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
