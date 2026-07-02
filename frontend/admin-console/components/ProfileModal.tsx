'use client';
import { useState, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { X, User as UserIcon, Shield, Mail, Building, Key, Loader2, CheckCircle2 } from 'lucide-react';
import { useAuth } from '../app/context/AuthContext';
import { useDesignSystem } from '../app/context/DesignSystemContext';

interface ProfileModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export default function ProfileModal({ isOpen, onClose }: ProfileModalProps) {
  const { theme } = useDesignSystem();
  const { user, updateTenantName } = useAuth();
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  
  const [isEditingCompany, setIsEditingCompany] = useState(false);
  const [editableCompanyName, setEditableCompanyName] = useState(user?.tenantName || '');
  const [companyLoading, setCompanyLoading] = useState(false);
  
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [mounted, setMounted] = useState(false);
  
  const [dashboardApiKey, setDashboardApiKey] = useState('');
  const [hasDashboardKey, setHasDashboardKey] = useState(false);
  const [keyLoading, setKeyLoading] = useState(false);

  useEffect(() => {
    setMounted(true);
    if (user?.tenantName) setEditableCompanyName(user.tenantName);
    
    // Fetch if dashboard key exists
    const fetchSettings = async () => {
      try {
        const token = localStorage.getItem('access_token');
        if (!token) return;
        const res = await fetch('/api/proxy/api/tenant/settings', {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (res.ok) {
          const data = await res.json();
          setHasDashboardKey(data.has_dashboard_key);
        }
      } catch (e) { console.error('Failed to fetch tenant settings'); }
    };
    if (user?.role === 'admin') fetchSettings();
    
    return () => setMounted(false);
  }, [user]);

  if (!isOpen || !mounted) return null;

  const handleUpdateCompany = async () => {
    if (!editableCompanyName.trim()) return;
    setError('');
    setSuccess('');
    setCompanyLoading(true);

    try {
      const token = localStorage.getItem('access_token');
      const resp = await fetch('/api/proxy/api/tenant/settings', {
        method: 'PUT',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ tenant_name: editableCompanyName })
      });

      if (resp.ok) {
        updateTenantName(editableCompanyName);
        setSuccess("Workspace name updated successfully!");
        setIsEditingCompany(false);
      } else {
        const data = await resp.json();
        const errorMessage = typeof data.detail === 'string' 
          ? data.detail 
          : (Array.isArray(data.detail) ? data.detail.map((e: any) => e.msg).join(', ') : "Failed to update workspace name");
        setError(errorMessage);
      }
    } catch (err) {
      setError("Network error occurred");
    } finally {
      setCompanyLoading(false);
    }
  };

  const handleUpdateDashboardKey = async () => {
    setError('');
    setSuccess('');
    setKeyLoading(true);

    try {
      const token = localStorage.getItem('access_token');
      const resp = await fetch('/api/proxy/api/tenant/settings', {
        method: 'PATCH',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ dashboard_api_key: dashboardApiKey })
      });

      if (resp.ok) {
        setSuccess("Dashboard API Key updated successfully!");
        setHasDashboardKey(!!dashboardApiKey);
        setDashboardApiKey(''); // Clear form on success
      } else {
        const data = await resp.json();
        setError(data.detail || "Failed to update Dashboard API Key");
      }
    } catch (err) {
      setError("Network error occurred");
    } finally {
      setKeyLoading(false);
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (newPassword !== confirmPassword) {
      setError("Passwords do not match");
      return;
    }
    setError('');
    setSuccess('');
    setLoading(true);

    try {
      const token = localStorage.getItem('access_token');
      const resp = await fetch('/api/proxy/api/auth/change-password', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ old_password: oldPassword, new_password: newPassword })
      });

      if (resp.ok) {
        setSuccess("Password changed successfully!");
        setOldPassword('');
        setNewPassword('');
        setConfirmPassword('');
      } else {
        const data = await resp.json();
        const errorMessage = typeof data.detail === 'string' 
          ? data.detail 
          : (Array.isArray(data.detail) ? data.detail.map((e: any) => e.msg).join(', ') : "Failed to change password");
        setError(errorMessage);
      }
    } catch (err) {
      setError("Network error occurred");
    } finally {
      setLoading(false);
    }
  };

  return createPortal(
    <div className="fixed inset-0 z-[9999] flex items-center justify-center p-4 sm:p-6 animate-in fade-in duration-200">
      <div className="absolute inset-0 bg-slate-950/40 backdrop-blur-md" onClick={onClose} />
      
      <div className={`relative w-full max-w-lg border rounded-[2rem] shadow-2xl flex flex-col max-h-[90vh] overflow-hidden animate-in zoom-in-95 duration-200 ${
        theme === 'dark' ? 'bg-slate-900 border-white/10 shadow-[0_0_50px_rgba(0,0,0,0.5)] glass-panel' : 'bg-white border-slate-200'
      }`}>
        {/* Pinned Header */}
        <div className={`p-6 border-b flex items-center justify-between shrink-0 ${
          theme === 'dark' ? 'bg-white/[0.02] border-white/5' : 'bg-slate-50 border-slate-100'
        }`}>
          <div className="flex items-center gap-4">
            <div className={`w-12 h-12 rounded-2xl flex items-center justify-center shadow-inner ${
              theme === 'dark' ? 'bg-blue-600/20 text-blue-400 border border-blue-500/20' : 'bg-blue-50 text-blue-600 border border-blue-100'
            }`}>
              <UserIcon size={24} />
            </div>
            <div>
              <h2 className={`text-xl font-black tracking-tight ${theme === 'dark' ? 'text-white' : 'text-slate-900'}`}>Your Profile</h2>
              <p className="text-xs text-slate-500 font-medium tracking-tight">Account settings and security</p>
            </div>
          </div>
          <button 
            onClick={onClose} 
            className={`w-10 h-10 flex items-center justify-center rounded-full transition-all border ${
              theme === 'dark' 
                ? 'hover:bg-white/5 text-slate-400 hover:text-white border-transparent hover:border-white/10' 
                : 'hover:bg-slate-100 text-slate-400 hover:text-slate-900 border-transparent hover:border-slate-200'
            }`}
          >
            <X size={24} />
          </button>
        </div>

        {/* Scrollable Body */}
        <div className="flex-1 overflow-y-auto p-6 space-y-8 custom-scrollbar">
          {/* User Details Section */}
          <div className="space-y-4">
            <div className="flex items-center gap-2 text-[10px] font-black text-slate-500 uppercase tracking-[0.2em] ml-1">
              Account Information
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className={`p-4 rounded-2xl border transition-colors group space-y-1 ${
                theme === 'dark' 
                  ? 'bg-white/[0.03] border-white/5 hover:border-blue-500/30' 
                  : 'bg-slate-50 border-slate-100 hover:border-blue-500/30'
              }`}>
                <div className="flex items-center gap-2 text-[10px] font-black text-slate-500 uppercase tracking-wider group-hover:text-blue-500 transition-colors">
                  <UserIcon size={12} /> Full Name
                </div>
                <div className={`text-sm font-bold truncate ${theme === 'dark' ? 'text-white' : 'text-slate-900'}`}>
                  {user?.name || <span className="text-slate-600 italic">Not set</span>}
                </div>
              </div>

              <div className={`p-4 rounded-2xl border transition-colors group space-y-1 ${
                theme === 'dark' 
                  ? 'bg-white/[0.03] border-white/5 hover:border-blue-500/30' 
                  : 'bg-slate-50 border-slate-100 hover:border-blue-500/30'
              }`}>
                <div className="flex items-center gap-2 text-[10px] font-black text-slate-500 uppercase tracking-wider group-hover:text-blue-500 transition-colors">
                  <Mail size={12} /> Email Address
                </div>
                <div className={`text-sm font-bold truncate break-all ${theme === 'dark' ? 'text-white' : 'text-slate-900'}`}>
                  {user?.email || <span className="text-slate-600 italic">Loading...</span>}
                </div>
              </div>

              <div className={`p-4 rounded-2xl border transition-colors group space-y-1 ${
                theme === 'dark' 
                  ? 'bg-white/[0.03] border-white/5 hover:border-blue-500/30' 
                  : 'bg-slate-50 border-slate-100 hover:border-blue-500/30'
              }`}>
                <div className="flex items-center gap-2 text-[10px] font-black text-slate-500 uppercase tracking-wider group-hover:text-blue-500 transition-colors">
                  <Shield size={12} /> System Permissions
                </div>
                <div className="flex items-center gap-2">
                  <span className={`px-2 py-0.5 text-[10px] font-black rounded-md uppercase border ${
                    theme === 'dark'
                      ? 'bg-blue-500/20 text-blue-400 border-blue-500/30'
                      : 'bg-blue-50 text-blue-600 border-blue-100'
                  }`}>
                    {user?.role || 'User'} Access
                  </span>
                </div>
              </div>

              <div className={`p-4 rounded-2xl border transition-colors group space-y-1 ${
                theme === 'dark' 
                  ? 'bg-white/[0.03] border-white/5 hover:border-blue-500/30' 
                  : 'bg-slate-50 border-slate-100 hover:border-blue-500/30'
              }`}>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 text-[10px] font-black text-slate-500 uppercase tracking-wider group-hover:text-blue-500 transition-colors">
                    <Building size={12} /> Workspace
                  </div>
                  {user?.role === 'admin' && !isEditingCompany && (
                    <button 
                      onClick={() => setIsEditingCompany(true)}
                      className="text-[10px] font-black text-blue-500 hover:text-blue-600 uppercase tracking-wider"
                    >
                      Edit
                    </button>
                  )}
                </div>
                {isEditingCompany ? (
                  <div className="flex items-center gap-2 mt-1">
                    <input 
                      type="text"
                      className={`flex-1 border rounded-lg px-2 py-1 text-xs font-medium outline-none transition-all ${
                        theme === 'dark'
                          ? 'bg-slate-950/50 border-white/10 text-white focus:border-blue-500/50'
                          : 'bg-white border-slate-200 text-slate-900 focus:border-blue-500'
                      }`}
                      value={editableCompanyName}
                      onChange={(e) => setEditableCompanyName(e.target.value)}
                      autoFocus
                    />
                    <button 
                      onClick={handleUpdateCompany}
                      disabled={companyLoading}
                      className="p-1 text-green-500 hover:text-green-400 disabled:opacity-50"
                    >
                      {companyLoading ? <Loader2 size={14} className="animate-spin" /> : <CheckCircle2 size={14} />}
                    </button>
                    <button 
                      onClick={() => {
                        setIsEditingCompany(false);
                        setEditableCompanyName(user?.tenantName || '');
                      }}
                      className="p-1 text-red-500 hover:text-red-400"
                    >
                      <X size={14} />
                    </button>
                  </div>
                ) : (
                  <div className={`text-sm font-bold truncate ${theme === 'dark' ? 'text-white' : 'text-slate-900'}`}>
                    {user?.tenantName || <span className="text-slate-600 italic">Personal</span>}
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Infrastructure Section */}
          {user?.role === 'admin' && (
          <div className="space-y-4 pt-4 border-t border-slate-100 dark:border-white/5">
            <div className="flex items-center gap-2 text-[10px] font-black text-slate-500 uppercase tracking-[0.2em] ml-1">
              Infrastructure Settings
            </div>
            <div className={`p-5 rounded-2xl border transition-colors group space-y-3 ${
              theme === 'dark' 
                ? 'bg-white/[0.03] border-white/5 hover:border-blue-500/30' 
                : 'bg-slate-50 border-slate-100 hover:border-blue-500/30'
            }`}>
              <div>
                <div className="flex items-center gap-2 text-xs font-black text-slate-500 uppercase tracking-wider group-hover:text-blue-500 transition-colors">
                  <Shield size={14} /> Dashboard Metrics API Key
                </div>
                <p className="text-xs text-slate-500 mt-1 mb-3">
                  This dedicated LLM API Key powers background operations like Sentiment Analysis and Topic Extraction. It is safely isolated from external chat users.
                </p>
              </div>
              
              <div className="flex items-center gap-2">
                <div className="relative flex-1 group/input">
                  <Key className={`absolute left-3 top-1/2 -translate-y-1/2 transition-colors ${
                    theme === 'dark' ? 'text-slate-600 group-focus-within/input:text-blue-400' : 'text-slate-400 group-focus-within/input:text-blue-500'
                  }`} size={14} />
                  <input 
                    type="password"
                    disabled={keyLoading}
                    className={`w-full h-10 border rounded-xl pl-9 pr-4 text-xs font-medium outline-none transition-all ${
                      theme === 'dark'
                        ? 'bg-slate-950/50 border-white/10 text-white placeholder:text-slate-700 focus:border-blue-500/50'
                        : 'bg-white border-slate-200 text-slate-900 placeholder:text-slate-300 focus:border-blue-500'
                    }`}
                    value={dashboardApiKey}
                    onChange={(e) => setDashboardApiKey(e.target.value)}
                    placeholder={hasDashboardKey ? "•••••••••••••••••••••••• (Set)" : "sk-..."}
                  />
                </div>
                <button 
                  onClick={handleUpdateDashboardKey}
                  disabled={keyLoading || (!dashboardApiKey && !hasDashboardKey)}
                  className="h-10 px-4 bg-slate-900 dark:bg-white text-white dark:text-slate-900 rounded-xl text-xs font-bold hover:bg-slate-800 dark:hover:bg-slate-100 transition-colors flex items-center gap-2 disabled:opacity-50"
                >
                  {keyLoading ? <Loader2 size={14} className="animate-spin" /> : 'Save Key'}
                </button>
              </div>
            </div>
          </div>
          )}

          {/* Security Section */}
          <div className="space-y-6 pt-4 border-t border-slate-100 dark:border-white/5">
            <div className={`flex items-center gap-2 text-[10px] font-black text-slate-500 uppercase tracking-[0.2em] ml-1 border-b pb-2 ${
              theme === 'dark' ? 'border-white/5' : 'border-slate-100'
            }`}>
              Security Settings
            </div>

            <form onSubmit={handleChangePassword} className="space-y-5">
              {error && <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 text-xs font-bold leading-relaxed">{error}</div>}
              {success && <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-500 text-xs font-bold flex items-center gap-3">
                <CheckCircle2 size={16} /> {success}
              </div>}

              <div className="space-y-2">
                <label className="text-[10px] font-black text-slate-500 uppercase ml-2 tracking-widest">Current Password</label>
                <div className="relative group">
                   <Key className={`absolute left-4 top-1/2 -translate-y-1/2 transition-colors ${
                     theme === 'dark' ? 'text-slate-600 group-focus-within:text-blue-400' : 'text-slate-400 group-focus-within:text-blue-500'
                   }`} size={16} />
                  <input 
                    type="password"
                    value={oldPassword}
                    onChange={e => setOldPassword(e.target.value)}
                    className={`w-full h-12 border rounded-2xl pl-12 pr-4 text-sm font-medium outline-none transition-all ${
                      theme === 'dark'
                        ? 'bg-slate-950/50 border-white/10 text-white placeholder:text-slate-700 focus:border-blue-500/50 focus:ring-4 focus:ring-blue-500/10'
                        : 'bg-white border-slate-200 text-slate-900 placeholder:text-slate-300 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/5'
                    }`}
                    placeholder="Enter your current password"
                    required
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <label className="text-[10px] font-black text-slate-500 uppercase ml-2 tracking-widest">New Password</label>
                  <input 
                    type="password"
                    value={newPassword}
                    onChange={e => setNewPassword(e.target.value)}
                    className={`w-full h-12 border rounded-2xl px-4 text-sm font-medium outline-none transition-all ${
                      theme === 'dark'
                        ? 'bg-slate-950/50 border-white/10 text-white placeholder:text-slate-700 focus:border-blue-500/50 focus:ring-4 focus:ring-blue-500/10'
                        : 'bg-white border-slate-200 text-slate-900 placeholder:text-slate-300 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/5'
                    }`}
                    placeholder="Min 8 characters"
                    required
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-[10px] font-black text-slate-500 uppercase ml-2 tracking-widest">Confirm New</label>
                  <input 
                    type="password"
                    value={confirmPassword}
                    onChange={e => setConfirmPassword(e.target.value)}
                    className={`w-full h-12 border rounded-2xl px-4 text-sm font-medium outline-none transition-all ${
                      theme === 'dark'
                        ? 'bg-slate-950/50 border-white/10 text-white placeholder:text-slate-700 focus:border-blue-500/50 focus:ring-4 focus:ring-blue-500/10'
                        : 'bg-white border-slate-200 text-slate-900 placeholder:text-slate-300 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/5'
                    }`}
                    placeholder="Repeat new password"
                    required
                  />
                </div>
              </div>

              <button 
                type="submit"
                disabled={loading}
                className="w-full h-14 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white rounded-2xl font-black text-sm shadow-xl shadow-blue-600/20 active:scale-[0.98] transition-all flex items-center justify-center gap-3 disabled:opacity-50 disabled:grayscale"
              >
                {loading ? <Loader2 size={20} className="animate-spin" /> : (
                  <>
                    <Key size={18} />
                    Update Security Credentials
                  </>
                )}
              </button>
            </form>
          </div>
        </div>
      </div>

      <style jsx>{`
        .custom-scrollbar::-webkit-scrollbar {
          width: 5px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
          background: transparent;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
          background: ${theme === 'dark' ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)'};
          border-radius: 10px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover {
          background: ${theme === 'dark' ? 'rgba(255, 255, 255, 0.2)' : 'rgba(0, 0, 0, 0.2)'};
        }
      `}</style>
    </div>,
    document.body
  );
}
