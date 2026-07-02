"use client";

import { useState, useEffect } from 'react';
import { 
  Users, 
  UserPlus, 
  Shield, 
  Trash2, 
  ShieldCheck, 
  Mail, 
  CheckCircle2, 
  ChevronDown, 
  ArrowLeft,
  Sparkles,
  ChevronRight,
  Fingerprint,
  Cpu
} from 'lucide-react';
import { fetchWithAuth } from '@/lib/api';
import { useRouter } from 'next/navigation';

interface WorkspaceMember {
  id: number;
  email: string;
  name: string;
  department: string | null;
  role: string;
}

export default function WorkspacePage() {
  const router = useRouter();
  const [members, setMembers] = useState<WorkspaceMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  const [isInviteModalOpen, setIsInviteModalOpen] = useState(false);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteName, setInviteName] = useState('');
  const [inviteRole, setInviteRole] = useState('viewer');
  const [inviteDept, setInviteDept] = useState('');
  const [inviteLoading, setInviteLoading] = useState(false);
  const [inviteResult, setInviteResult] = useState<{email: string, pass: string} | null>(null);

  const fetchMembers = async () => {
    setLoading(true);
    try {
      const res = await fetchWithAuth('/api/proxy/api/workspace/members');
      if (res.ok) {
        setMembers(await res.json());
      }
    } catch (e) {
      setError('Network synchronization failure.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMembers();
  }, []);

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    setInviteLoading(true);
    setError('');
    try {
      const res = await fetchWithAuth('/api/proxy/api/workspace/invites', {
        method: 'POST',
        body: JSON.stringify({
          email: inviteEmail,
          name: inviteName,
          role: inviteRole,
          department: inviteDept || null,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setInviteResult({ email: inviteEmail, pass: data.temp_password });
        setInviteEmail('');
        setInviteName('');
        setInviteDept('');
        fetchMembers();
      } else {
        const err = await res.json();
        setError(err.detail || 'Invitation sequence failed.');
      }
    } catch (e) {
      setError('Network handshake error.');
    } finally {
      setInviteLoading(false);
    }
  };

  const handleUpdateRole = async (userId: number, newRole: string) => {
    try {
      const res = await fetchWithAuth(`/api/proxy/api/workspace/members/${userId}/role`, {
        method: 'PUT',
        body: JSON.stringify({ role: newRole }),
      });
      if (res.ok) fetchMembers();
    } catch (e) {}
  };

  const handleRemoveMember = async (userId: number) => {
    if (!confirm('Authorize node removal? All access credentials will be revoked immediately.')) return;
    try {
      const res = await fetchWithAuth(`/api/proxy/api/workspace/members/${userId}`, {
        method: 'DELETE',
      });
      if (res.ok) fetchMembers();
    } catch (e) {}
  };

  return (
    <div className="min-h-screen bg-[#02040a] p-8 lg:p-12 relative overflow-hidden animate-in fade-in duration-700">
      
      {/* Dynamic Background Accents */}
      <div className="absolute top-[-10%] right-[-10%] w-[50%] h-[50%] bg-blue-600/5 rounded-full blur-[120px]"></div>

      <div className="max-w-6xl mx-auto w-full relative z-10 space-y-12">
        
        {/* Navigation & Header */}
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-8">
          <div>
            <button 
              onClick={() => router.push('/dashboard')}
              className="flex items-center gap-2 mb-6 text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 hover:text-blue-400 transition-colors group"
            >
              <ArrowLeft size={14} className="group-hover:-translate-x-1 transition-transform" />
              Return to Nexus
            </button>
            <div className="flex items-center gap-2 mb-4">
              <Users size={16} className="text-blue-500" />
              <span className="text-[10px] font-black uppercase tracking-[0.4em] text-blue-400">Organizational Governance</span>
            </div>
            <h1 className="text-5xl font-black tracking-tighter text-white uppercase">Workspace Hub</h1>
            <p className="text-slate-400 font-medium text-xl mt-2 max-w-2xl">
              Calibrate team access clusters, authorize node operators, and secure institutional collaboration.
            </p>
          </div>

          <button 
            onClick={() => {
              setIsInviteModalOpen(true);
              setInviteResult(null);
              setError('');
            }}
            className="h-14 px-8 rounded-2xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-black uppercase tracking-widest transition-all shadow-xl shadow-blue-600/20 flex items-center gap-3 active:scale-95"
          >
            <UserPlus size={18} /> Authorize Member
          </button>
        </div>

        {/* Members Matrix */}
        <div className="glass-obsidian rounded-[3rem] border border-white/5 overflow-hidden shadow-2xl">
          <div className="p-8 border-b border-white/5 flex items-center justify-between bg-white/[0.02]">
            <h3 className="text-[10px] font-black tracking-[0.3em] uppercase flex items-center gap-2 text-slate-400">
              <ShieldCheck size={16} className="text-blue-500" /> Authorized Operators
            </h3>
            <div className="text-[10px] font-black px-4 py-1.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">
              {members.length} ACTIVE NODES
            </div>
          </div>
          
          <div className="overflow-x-auto custom-scrollbar">
            <table className="w-full text-left">
              <thead>
                <tr className="text-[9px] font-black uppercase tracking-[0.4em] text-slate-500 bg-white/5 border-b border-white/5">
                  <th className="px-10 py-6">Operator Identity</th>
                  <th className="px-10 py-6">Division</th>
                  <th className="px-10 py-6">Clearance Level</th>
                  <th className="px-10 py-6 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {loading ? (
                  <tr>
                    <td colSpan={4} className="px-10 py-24 text-center">
                      <div className="flex flex-col items-center gap-4 opacity-30">
                        <div className="w-8 h-8 border-2 border-blue-500/20 border-t-blue-500 rounded-full animate-spin"></div>
                        <p className="text-[10px] font-black uppercase tracking-[0.4em] text-blue-400">Syncing Identity Directory...</p>
                      </div>
                    </td>
                  </tr>
                ) : members.length === 0 ? (
                  <tr><td colSpan={4} className="px-10 py-24 text-center text-slate-500 font-bold uppercase text-xs">No authorized members detected.</td></tr>
                ) : (
                  members.map(member => (
                    <tr key={member.id} className="group hover:bg-white/[0.02] transition-colors">
                      <td className="px-10 py-6">
                        <div className="flex items-center gap-5">
                          <div className="w-12 h-12 rounded-2xl bg-blue-600/10 border border-blue-500/20 flex items-center justify-center font-black text-xl text-blue-400 group-hover:scale-110 transition-transform">
                            {member.name.charAt(0)}
                          </div>
                          <div>
                            <div className="text-sm font-black text-white uppercase tracking-tight">{member.name}</div>
                            <div className="text-[10px] font-bold text-slate-500 flex items-center gap-2 mt-0.5"><Mail size={12} className="text-blue-500/50" /> {member.email}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-10 py-6">
                        <span className="text-[10px] font-black uppercase tracking-widest text-slate-400 border border-white/5 px-3 py-1.5 rounded-xl bg-white/5">
                          {member.department || 'GLOBAL'}
                        </span>
                      </td>
                      <td className="px-10 py-6">
                        <div className="relative inline-block">
                          <select
                            value={member.role}
                            onChange={(e) => handleUpdateRole(member.id, e.target.value)}
                            className={`appearance-none pl-5 pr-12 py-2 rounded-2xl text-[10px] font-black uppercase tracking-[0.2em] outline-none border transition-all cursor-pointer ${
                              member.role === 'admin' 
                                ? 'bg-red-500/10 text-red-500 border-red-500/20 hover:bg-red-500/20'
                                : member.role === 'editor'
                                ? 'bg-blue-500/10 text-blue-400 border-blue-500/20 hover:bg-blue-500/20'
                                : 'bg-white/5 text-slate-400 border-white/10 hover:bg-white/10'
                            }`}
                          >
                            <option value="viewer">VIEWER</option>
                            <option value="editor">EDITOR</option>
                            <option value="admin">ADMIN</option>
                          </select>
                          <ChevronDown size={14} className={`absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none ${member.role === 'admin' ? 'text-red-500' : member.role === 'editor' ? 'text-blue-500' : 'text-slate-500'}`} />
                        </div>
                      </td>
                      <td className="px-10 py-6 text-right">
                        <button 
                          onClick={() => handleRemoveMember(member.id)}
                          className="p-3 rounded-2xl transition-all opacity-0 group-hover:opacity-100 text-slate-600 hover:bg-red-500/10 hover:text-red-400"
                          title="Revoke Node Access"
                        >
                          <Trash2 size={18} />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Security Badges */}
        <div className="flex items-center justify-center gap-12 py-8 opacity-20">
            <div className="flex items-center gap-3">
              <ShieldCheck size={18} className="text-blue-500" />
              <span className="text-[10px] font-black uppercase tracking-[0.4em] text-white">Institutional Authentication</span>
            </div>
            <div className="w-1 h-1 rounded-full bg-white/30"></div>
            <div className="flex items-center gap-3">
              <Fingerprint size={18} className="text-blue-500" />
              <span className="text-[10px] font-black uppercase tracking-[0.4em] text-white">Sovereign Data Isolation</span>
            </div>
        </div>

      </div>

      {/* Invite Modal */}
      {isInviteModalOpen && (
        <div className="fixed inset-0 bg-[#02040a]/90 backdrop-blur-xl z-50 flex items-center justify-center p-6 animate-in fade-in duration-500">
          <div className="glass-obsidian rounded-[3rem] border border-white/5 p-12 max-w-xl w-full shadow-2xl animate-in zoom-in-95 duration-500">
            
            <div className="flex items-center justify-between mb-10">
               <div>
                  <h2 className="text-3xl font-black text-white tracking-tight uppercase">Authorize Operator</h2>
                  <p className="text-xs font-medium text-slate-500 mt-1">Initialize a new node connection to your grid.</p>
               </div>
               <button onClick={() => setIsInviteModalOpen(false)} className="w-12 h-12 rounded-2xl bg-white/5 border border-white/5 flex items-center justify-center text-slate-500 hover:text-white transition-all">
                  <X className="w-6 h-6" />
               </button>
            </div>
            
            <div className="space-y-8">
              {inviteResult ? (
                <div className="space-y-8 py-4 animate-in slide-in-from-bottom-6">
                  <div className="w-20 h-20 bg-emerald-600/10 border border-emerald-500/20 text-emerald-400 rounded-[1.5rem] flex items-center justify-center animate-pulse">
                    <CheckCircle2 size={40} />
                  </div>
                  <div>
                    <h3 className="text-2xl font-black text-white mb-2 uppercase tracking-tight">Authorization Sent</h3>
                    <p className="text-sm font-medium text-slate-500 leading-relaxed">
                      Session credential initialized. Transmit this temporary encryption key to <span className="text-blue-400 font-bold underline">{inviteResult.email}</span>.
                    </p>
                  </div>
                  <div className="bg-[#050810] border border-white/5 rounded-[1.5rem] p-6 flex items-center justify-between group transition-all hover:border-blue-500/30">
                    <code className="text-2xl font-mono text-blue-500 tracking-[0.2em] font-black">
                      {inviteResult.pass}
                    </code>
                    <button 
                      onClick={() => {
                        navigator.clipboard.writeText(inviteResult.pass);
                        alert("Credential copied to secure clipboard.");
                      }}
                      className="h-10 px-4 text-[9px] font-black uppercase tracking-widest bg-blue-600 text-white hover:bg-blue-500 rounded-xl transition-all shadow-lg"
                    >
                      SECURE COPY
                    </button>
                  </div>
                  <button 
                    onClick={() => setIsInviteModalOpen(false)}
                    className="w-full py-6 bg-white/5 border border-white/5 text-slate-400 hover:text-white transition-all rounded-[1.5rem] text-[10px] font-black uppercase tracking-[0.4em]"
                  >
                    Done
                  </button>
                </div>
              ) : (
                <form onSubmit={handleInvite} className="space-y-6">
                  {error && <div className="p-4 bg-red-500/10 border border-red-500/20 rounded-2xl text-red-500 text-[10px] font-black uppercase tracking-widest text-center">{error}</div>}
                  
                  <div className="space-y-3">
                    <label className="text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 px-1">Network Identity</label>
                    <input 
                      type="email" required
                      value={inviteEmail} onChange={e => setInviteEmail(e.target.value)}
                      className="w-full bg-white/5 border border-white/5 rounded-2xl px-6 py-4 text-sm font-bold text-white focus:outline-none focus:border-blue-500/50 transition-all placeholder:text-slate-800"
                      placeholder="operator@nexus.vocalis.ai"
                    />
                  </div>
                  
                  <div className="grid grid-cols-2 gap-5">
                    <div className="space-y-3">
                      <label className="text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 px-1">Full Name</label>
                      <input 
                        type="text" required
                        value={inviteName} onChange={e => setInviteName(e.target.value)}
                        className="w-full bg-white/5 border border-white/5 rounded-2xl px-6 py-4 text-sm font-bold text-white focus:outline-none focus:border-blue-500/50 transition-all placeholder:text-slate-800"
                        placeholder="Operator Name"
                      />
                    </div>
                    <div className="space-y-3">
                      <label className="text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 px-1">Division</label>
                      <input 
                        type="text" 
                        value={inviteDept} onChange={e => setInviteDept(e.target.value)}
                        className="w-full bg-white/5 border border-white/5 rounded-2xl px-6 py-4 text-sm font-bold text-white focus:outline-none focus:border-blue-500/50 transition-all placeholder:text-slate-800"
                        placeholder="Engineering"
                      />
                    </div>
                  </div>

                  <div className="space-y-3">
                    <label className="text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 px-1">Clearance Tier</label>
                    <select 
                      value={inviteRole} onChange={e => setInviteRole(e.target.value)}
                      className="w-full bg-white/5 border border-white/5 rounded-2xl px-6 py-4 text-[11px] font-black uppercase tracking-[0.2em] text-blue-400 outline-none focus:border-blue-500/50 transition-all cursor-pointer"
                    >
                      <option value="viewer">VIEWER - READ-ONLY ACCESS</option>
                      <option value="editor">EDITOR - NODE ORCHESTRATION</option>
                      <option value="admin">ADMIN - GLOBAL GRID CONTROL</option>
                    </select>
                  </div>

                  <div className="pt-6 flex items-center gap-4">
                    <button type="button" onClick={() => setIsInviteModalOpen(false)} className="flex-1 py-5 rounded-2xl text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 hover:text-white hover:bg-white/5 transition-all">
                      Abort
                    </button>
                    <button type="submit" disabled={inviteLoading} className="flex-[2] py-5 bg-blue-600 hover:bg-blue-500 text-white rounded-2xl text-[10px] font-black uppercase tracking-[0.3em] transition-all shadow-xl shadow-blue-600/20 disabled:opacity-50">
                      {inviteLoading ? 'AUTHORIZING...' : 'INITIALIZE INVITE'}
                    </button>
                  </div>
                </form>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function X(props: any) {
  return (
    <svg {...props} width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
      <path d="M18 6 6 18M6 6l12 12" />
    </svg>
  );
}
