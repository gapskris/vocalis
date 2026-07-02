"use client";

import { useState, useEffect } from 'react';
import { Users, X, Shield, Plus, ShieldCheck, Mail, Search, Trash2, ShieldAlert } from 'lucide-react';
import { fetchWithAuth } from '@/lib/api';
import { useDesignSystem } from '../app/context/DesignSystemContext';

interface BotMember {
  user_id: number;
  bot_role: string;
  name: string;
  email: string;
  global_role: string;
}

interface WorkspaceUser {
  id: number;
  email: string;
  name: string;
  role: string;
}

export default function BotAccessModal({
  botId,
  botName,
  isOpen,
  onClose
}: {
  botId: number;
  botName: string;
  isOpen: boolean;
  onClose: () => void;
}) {
  const { designMode } = useDesignSystem();
  const theme = designMode === 'modern' ? {
    text: 'text-slate-900',
    textMuted: 'text-slate-500'
  } : {
    text: 'text-white',
    textMuted: 'text-slate-400'
  };
  
  const [members, setMembers] = useState<BotMember[]>([]);
  const [workspaceUsers, setWorkspaceUsers] = useState<WorkspaceUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    if (isOpen) {
      fetchMembers();
      fetchWorkspaceUsers();
    }
  }, [isOpen, botId]);

  const fetchMembers = async () => {
    setLoading(true);
    try {
      const res = await fetchWithAuth(`/api/proxy/api/bots/${botId}/members`);
      if (res.ok) setMembers(await res.json());
      else setError('Failed to load bot members / permission denied.');
    } catch (e) {
      setError('Network error');
    } finally {
      setLoading(false);
    }
  };

  const fetchWorkspaceUsers = async () => {
    try {
      const res = await fetchWithAuth('/api/proxy/api/workspace/members');
      if (res.ok) {
        setWorkspaceUsers(await res.json());
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleAddMember = async (userId: number) => {
    try {
      const res = await fetchWithAuth(`/api/proxy/api/bots/${botId}/members`, {
        method: 'POST',
        body: JSON.stringify({ user_id: userId, role: 'viewer' })
      });
      if (res.ok) {
        fetchMembers();
      } else {
        const err = await res.json();
        alert(err.detail || 'Failed to add member');
      }
    } catch (e) {
      alert('Network error adding member');
    }
  };

  const handleUpdateRole = async (userId: number, role: string) => {
    try {
      const res = await fetchWithAuth(`/api/proxy/api/bots/${botId}/members/${userId}/role`, {
        method: 'PUT',
        body: JSON.stringify({ role })
      });
      if (res.ok) fetchMembers();
      else alert('Failed to update role');
    } catch (e) {
      alert('Network error');
    }
  };

  const handleRemoveMember = async (userId: number) => {
    try {
      const res = await fetchWithAuth(`/api/proxy/api/bots/${botId}/members/${userId}`, {
        method: 'DELETE'
      });
      if (res.ok) fetchMembers();
      else alert('Failed to remove member');
    } catch (e) {
      alert('Network error');
    }
  };

  if (!isOpen) return null;

  // Filter out users who are already members
  const memberIds = new Set(members.map(m => m.user_id));
  const availableUsers = workspaceUsers.filter(u => !memberIds.has(u.id) && u.role !== 'admin');
  
  const filteredUsers = availableUsers.filter(u => 
    u.name.toLowerCase().includes(searchQuery.toLowerCase()) || 
    u.email.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="fixed inset-0 bg-black/60 z-[100] flex items-center justify-center p-4 backdrop-blur-sm" onClick={onClose}>
      <div 
        className={`rounded-2xl shadow-2xl max-w-3xl w-full max-h-[90vh] flex flex-col overflow-hidden border ${designMode === 'modern' ? 'bg-white border-slate-200' : 'bg-slate-900 border-white/10'}`} 
        onClick={e => e.stopPropagation()}
      >
        <div className={`p-6 border-b flex justify-between items-center ${designMode === 'modern' ? 'bg-slate-50 border-slate-200' : 'bg-slate-800/50 border-white/10'}`}>
          <div>
            <h2 className={`text-xl font-black tracking-tight ${theme.text}`}>Manage Access</h2>
            <p className={`text-sm mt-1 ${theme.textMuted}`}>Control who can view and edit <span className="font-bold">{botName}</span></p>
          </div>
          <button onClick={onClose} className={`p-2 rounded-full transition-colors ${designMode === 'modern' ? 'hover:bg-slate-200 text-slate-500' : 'hover:bg-white/10 text-slate-400'}`}>
            <X size={20} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6 flex flex-col gap-8 md:flex-row">
          
          {/* Current Members Section */}
          <div className="flex-1 space-y-4">
            <h3 className={`text-sm font-bold uppercase tracking-wider flex items-center gap-2 ${theme.textMuted}`}>
              <ShieldCheck size={16} className="text-emerald-500" /> Active Members
            </h3>
            
            {error ? (
              <div className="p-4 bg-red-500/10 text-red-500 text-sm font-bold rounded-xl border border-red-500/20">{error}</div>
            ) : loading ? (
              <div className="animate-pulse flex gap-2">
                <div className="w-8 h-8 rounded-full bg-slate-300 dark:bg-slate-700"></div>
                <div className="w-1/2 h-8 rounded-lg bg-slate-300 dark:bg-slate-700"></div>
              </div>
            ) : members.length === 0 ? (
              <p className={`text-sm italic ${theme.textMuted}`}>No explicit members found. Global admins have access automatically.</p>
            ) : (
              <div className="space-y-3">
                {members.map(m => (
                  <div key={m.user_id} className={`flex items-center justify-between p-3 rounded-xl border transition-colors ${designMode === 'modern' ? 'bg-slate-50 border-slate-200 hover:bg-slate-100' : 'bg-white/5 border-white/10 hover:bg-white/10'}`}>
                    <div className="flex items-center gap-3">
                      <div className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-sm ${designMode === 'modern' ? 'bg-indigo-100 text-indigo-600' : 'bg-indigo-500/20 text-indigo-400'}`}>
                        {m.name.charAt(0).toUpperCase()}
                      </div>
                      <div>
                         <div className={`font-bold text-sm ${theme.text}`}>{m.name}</div>
                         <div className={`text-xs ${theme.textMuted}`}>{m.email}</div>
                      </div>
                    </div>
                    
                    <div className="flex items-center gap-2">
                      <select
                        value={m.bot_role}
                        onChange={(e) => handleUpdateRole(m.user_id, e.target.value)}
                        className={`text-xs font-bold uppercase px-2 py-1 rounded border outline-none cursor-pointer ${m.bot_role === 'owner' ? (designMode === 'modern' ? 'bg-purple-100 text-purple-700 border-purple-200' : 'bg-purple-500/20 text-purple-400 border-purple-500/30') : (designMode === 'modern' ? 'bg-white border-slate-200 text-slate-700' : 'bg-slate-800 border-slate-600 text-slate-300')}`}
                      >
                        <option value="viewer">Viewer</option>
                        <option value="editor">Editor</option>
                        <option value="owner">Owner</option>
                      </select>
                      
                      <button 
                        onClick={() => handleRemoveMember(m.user_id)}
                        className={`p-1.5 rounded transition-colors ${designMode === 'modern' ? 'text-slate-400 hover:text-red-500 hover:bg-red-50' : 'text-slate-500 hover:text-red-400 hover:bg-red-500/10'}`}
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
            
            <div className={`mt-4 p-4 rounded-xl text-xs flex gap-3 leading-relaxed border ${designMode === 'modern' ? 'bg-blue-50 text-blue-800 border-blue-100' : 'bg-blue-500/10 text-blue-300 border-blue-500/20'}`}>
              <ShieldAlert size={16} className="shrink-0 mt-0.5" />
              <p>Bot-level roles apply only to this specific assistant. <b>Viewers</b> can chat, <b>Editors</b> can update settings and data sources, and <b>Owners</b> can delete the bot or manage access.</p>
            </div>
            
          </div>

          {/* Add Members Section */}
          <div className={`md:w-72 flex flex-col border-t md:border-t-0 md:border-l pt-6 md:pt-0 md:pl-6 ${designMode === 'modern' ? 'border-slate-200' : 'border-white/10'}`}>
            <h3 className={`text-sm font-bold uppercase tracking-wider mb-4 ${theme.textMuted}`}>Add from Hub</h3>
            
            <div className="relative mb-4">
              <Search size={14} className={`absolute left-3 top-1/2 -translate-y-1/2 ${theme.textMuted}`} />
              <input 
                type="text" 
                placeholder="Search teammates..."
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                className={`w-full pl-9 pr-4 py-2 text-sm rounded-lg outline-none border transition-all ${designMode === 'modern' ? 'bg-slate-50 border-slate-200 focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 text-slate-900' : 'bg-slate-800 border-slate-700 focus:border-indigo-500 text-white'}`}
              />
            </div>
            
            <div className="flex-1 overflow-y-auto space-y-2 max-h-64 md:max-h-full pr-2">
              {filteredUsers.length === 0 ? (
                <p className={`text-xs text-center italic py-4 ${theme.textMuted}`}>No eligible users found.</p>
              ) : (
                filteredUsers.map(u => (
                  <div key={u.id} className={`flex items-center justify-between p-2.5 rounded-lg border transition-all group ${designMode === 'modern' ? 'bg-white border-slate-100 hover:border-slate-300 hover:shadow-sm' : 'bg-slate-800/50 border-white/5 hover:border-white/20'}`}>
                    <div className="truncate pr-3">
                      <div className={`text-sm font-bold truncate ${theme.text}`}>{u.name}</div>
                      <div className={`text-[10px] truncate ${theme.textMuted}`}>{u.email}</div>
                    </div>
                    <button 
                      onClick={() => handleAddMember(u.id)}
                      className="p-1.5 shrink-0 rounded-md bg-indigo-500 text-white opacity-0 group-hover:opacity-100 transition-all hover:bg-indigo-600 shadow-sm"
                      title="Add as Viewer"
                    >
                      <Plus size={14} />
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
          
        </div>
      </div>
    </div>
  );
}
