'use client';
import { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { 
  Users, 
  UserPlus, 
  ShieldAlert, 
  Key, 
  UserX, 
  CheckCircle2, 
  AlertCircle,
  MoreVertical,
  Search,
  Loader2,
  Lock,
  Unlock
} from 'lucide-react';
import { useToast } from '../context/ToastContext';
import ConfirmModal from '../../components/ConfirmModal';
import { useDesignSystem } from '../context/DesignSystemContext';

interface TeamUser {
  id: number;
  name: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export default function TeamPage() {
  const { designMode } = useDesignSystem();
  const { user: currentUser } = useAuth();
  const { showToast } = useToast();
  const [users, setUsers] = useState<TeamUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [resetModalUser, setResetModalUser] = useState<TeamUser | null>(null);
  const [newPassword, setNewPassword] = useState('');
  const [isResetting, setIsResetting] = useState(false);
  const [toggleConfirmUser, setToggleConfirmUser] = useState<TeamUser | null>(null);

  useEffect(() => {
    fetchUsers();
  }, []);

  const fetchUsers = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/proxy/api/tenant/users', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setUsers(data);
      } else {
        showToast('Failed to load team members');
      }
    } catch (err) {
      console.error('Error fetching users:', err);
      showToast('Network error');
    } finally {
      setLoading(false);
    }
  };

  const toggleUserStatus = async (user: TeamUser) => {
    if (user.id === currentUser?.id) {
      showToast('You cannot deactivate your own account.');
      return;
    }
    setToggleConfirmUser(user);
  };

  const confirmToggleUserStatus = async () => {
    const user = toggleConfirmUser;
    setToggleConfirmUser(null);
    if (!user) return;

    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch(`/api/proxy/api/tenant/users/${user.id}/status`, {
        method: 'PATCH',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ is_active: !user.is_active })
      });

      if (res.ok) {
        showToast(user.is_active ? 'User blocked' : 'User unblocked');
        fetchUsers();
      } else {
        const error = await res.json();
        showToast(error.detail || 'Failed to update user status');
      }
    } catch (err) {
      showToast('Network error');
    }
  };

  const handleResetPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resetModalUser) return;
    if (newPassword.length < 8) {
      showToast('Password must be at least 8 characters');
      return;
    }

    setIsResetting(true);
    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch(`/api/proxy/api/tenant/users/${resetModalUser.id}/reset-password`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ new_password: newPassword })
      });

      if (res.ok) {
        showToast(`Password for ${resetModalUser.name} has been reset.`);
        setResetModalUser(null);
        setNewPassword('');
      } else {
        const error = await res.json();
        showToast(error.detail || 'Failed to reset password');
      }
    } catch (err) {
      showToast('Network error');
    } finally {
      setIsResetting(false);
    }
  };

  const filteredUsers = users.filter(u => 
    u.name.toLowerCase().includes(searchQuery.toLowerCase()) || 
    u.email.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className={`p-8 min-h-full transition-colors duration-300 ${designMode === 'modern' ? 'bg-slate-50' : 'bg-slate-950'}`}>
      <div className="max-w-7xl mx-auto space-y-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="text-header-main flex items-center gap-3">
              <Users className="text-blue-500" />
              Team Management
            </h1>
            <p className="text-body-muted mt-2">Manage user access and security for {currentUser?.tenantName}.</p>
          </div>
          <button className="bg-blue-600 hover:bg-blue-500 text-white px-6 py-2.5 rounded-xl font-extrabold flex items-center gap-2 transition-all shadow-lg shadow-blue-500/20 active:scale-95 disabled:opacity-50" disabled title="Coming Soon">
            <UserPlus size={18} />
            Invite Member (SOON)
          </button>
        </div>

        {/* Search & Stats */}
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          <div className="lg:col-span-3 relative group">
            <Search className={`absolute left-4 top-1/2 -translate-y-1/2 transition-colors ${
              designMode === 'modern' ? 'text-slate-400 group-focus-within:text-blue-500' : 'text-slate-500 group-focus-within:text-blue-400'
            }`} size={18} />
            <input 
              type="text" 
              placeholder="Search by name or email..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className={`w-full border rounded-2xl py-3 pl-12 pr-4 transition-all text-sm font-medium outline-none ${
                designMode === 'modern'
                  ? 'bg-white border-slate-200 text-slate-900 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/5'
                  : 'bg-slate-900 border-white/10 text-white focus:border-blue-500/50'
              }`}
            />
          </div>
          <div className={`border rounded-2xl p-4 flex items-center justify-between transition-all ${
            designMode === 'modern' ? 'bg-white border-slate-200 shadow-sm' : 'bg-white/5 border-white/10'
          }`}>
            <div>
              <p className="text-[10px] font-black uppercase tracking-[0.1em] text-slate-500">Total Users</p>
              <p className={`text-2xl font-black mt-1 ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>{users.length}</p>
            </div>
            <Users className={designMode === 'modern' ? 'text-slate-300' : 'text-slate-600'} size={24} />
          </div>
        </div>

        {/* Users Table */}
        <div className="card-container overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className={`border-b text-[10px] font-black uppercase tracking-[0.1em] ${
                  designMode === 'modern' ? 'bg-slate-50/50 border-slate-100 text-slate-500' : 'bg-white/[0.02] border-white/5 text-slate-400'
                }`}>
                  <th className="px-6 py-4">User</th>
                  <th className="px-6 py-4">Role</th>
                  <th className="px-6 py-4">Status</th>
                  <th className="px-6 py-4">Joined</th>
                  <th className="px-6 py-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className={`divide-y ${designMode === 'modern' ? 'divide-slate-100' : 'divide-white/5'}`}>
                {loading ? (
                  <tr>
                    <td colSpan={5} className="px-6 py-12 text-center text-slate-500">
                      <Loader2 className="animate-spin mx-auto mb-2 text-blue-500" size={24} />
                      Loading team members...
                    </td>
                  </tr>
                ) : filteredUsers.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-6 py-12 text-center text-slate-500">
                      No users found matching your search.
                    </td>
                  </tr>
                ) : (
                  filteredUsers.map((u) => (
                    <tr key={u.id} className={`transition-colors group ${
                      designMode === 'modern' ? 'hover:bg-slate-50' : 'hover:bg-white/[0.02]'
                    }`}>
                      <td className="px-6 py-5">
                        <div className="flex items-center gap-3">
                          <div className={`w-10 h-10 rounded-full flex items-center justify-center font-black text-xs border ${
                            designMode === 'modern' ? 'bg-blue-50 text-blue-600 border-blue-100' : 'bg-blue-600/20 text-blue-400 border-blue-500/10'
                          }`}>
                            {u.name.charAt(0).toUpperCase()}
                          </div>
                          <div>
                            <div className={`text-sm font-bold flex items-center gap-2 ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>
                              {u.name}
                              {u.id === currentUser?.id && <span className="text-[10px] bg-blue-500/10 text-blue-500 px-1.5 py-0.5 rounded font-black uppercase tracking-wider">You</span>}
                            </div>
                            <div className="text-[11px] text-slate-500 font-medium">{u.email}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-5">
                        <span className={`text-[11px] font-bold uppercase tracking-tight ${designMode === 'modern' ? 'text-slate-600' : 'text-slate-400'}`}>
                          {u.role === 'admin' ? 'Tenant Admin' : u.role}
                        </span>
                      </td>
                      <td className="px-6 py-5">
                        {u.is_active ? (
                          <span className={`flex items-center gap-1.5 text-[10px] font-black uppercase tracking-wider ${designMode === 'modern' ? 'text-emerald-600' : 'text-emerald-400'}`}>
                            <CheckCircle2 size={12} /> Active
                          </span>
                        ) : (
                          <span className={`flex items-center gap-1.5 text-[10px] font-black uppercase tracking-wider ${designMode === 'modern' ? 'text-red-500' : 'text-red-400'}`}>
                            <AlertCircle size={12} /> Blocked
                          </span>
                        )}
                      </td>
                      <td className={`px-6 py-5 text-[11px] font-bold tabular-nums ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-500'}`}>
                        {new Date(u.created_at).toLocaleDateString()}
                      </td>
                      <td className="px-6 py-5 text-right">
                        <div className="flex items-center justify-end gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                          <button 
                            onClick={() => setResetModalUser(u)}
                            className={`p-2 rounded-xl transition-all ${
                              designMode === 'modern' ? 'hover:bg-blue-50 text-slate-400 hover:text-blue-600' : 'hover:bg-blue-600/20 text-slate-400 hover:text-blue-400'
                            }`}
                            title="Reset Password"
                          >
                            <Key size={18} />
                          </button>
                          <button 
                             onClick={() => toggleUserStatus(u)}
                             disabled={u.id === currentUser?.id}
                             className={`p-2 rounded-xl transition-all ${
                               u.is_active 
                               ? (designMode === 'modern' ? 'hover:bg-red-50 text-slate-400 hover:text-red-500' : 'hover:bg-red-500/20 text-slate-400 hover:text-red-500')
                               : (designMode === 'modern' ? 'hover:bg-emerald-50 text-slate-400 hover:text-emerald-600' : 'hover:bg-emerald-500/20 text-slate-400 hover:text-emerald-500')
                             } disabled:opacity-0`}
                             title={u.is_active ? "Block User" : "Unblock User"}
                          >
                            {u.is_active ? <UserX size={18} /> : <Unlock size={18} />}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Password Reset Modal */}
        {resetModalUser && (
          <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-slate-950/20 backdrop-blur-md animate-in fade-in duration-200">
            <div className={`border rounded-[2rem] w-full max-w-md p-8 shadow-2xl relative animate-in zoom-in-95 duration-200 ${
              designMode === 'modern' ? 'bg-white border-slate-200' : 'bg-slate-900 border-white/10'
            }`}>
              <div className={`w-16 h-16 rounded-2xl flex items-center justify-center mb-6 shadow-xl ${
                designMode === 'modern' ? 'bg-blue-50 text-blue-600 shadow-blue-100/50' : 'bg-blue-500/10 text-blue-400'
              }`}>
                <Lock size={32} />
              </div>
              <h2 className={`text-2xl font-black mb-2 ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>Reset Password</h2>
              <p className="text-body-muted text-sm mb-6">
                Force a password reset for <span className={`${designMode === 'modern' ? 'text-slate-900' : 'text-white'} font-black`}>{resetModalUser.name}</span>.
              </p>

              <form onSubmit={handleResetPassword} className="space-y-4">
                <div className="space-y-2">
                  <label className="text-[10px] font-black text-slate-500 uppercase ml-2 tracking-widest">New Password</label>
                  <input 
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="At least 8 characters..."
                    className={`w-full border rounded-xl py-3 px-4 transition-all outline-none font-medium ${
                      designMode === 'modern'
                        ? 'bg-slate-50 border-slate-200 text-slate-900 focus:border-blue-500'
                        : 'bg-black/20 border-white/10 text-white focus:border-blue-500/50'
                    }`}
                    required
                    autoFocus
                  />
                </div>
                
                <div className="flex gap-4 pt-4">
                  <button 
                    type="button"
                    onClick={() => { setResetModalUser(null); setNewPassword(''); }}
                    className="flex-1 px-6 py-3 rounded-xl font-bold text-slate-500 hover:text-slate-900 hover:bg-slate-50 transition-all"
                  >
                    Cancel
                  </button>
                  <button 
                    type="submit"
                    disabled={isResetting}
                    className="flex-1 bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-xl font-bold transition-all shadow-lg shadow-blue-600/25 flex items-center justify-center gap-2 active:scale-95"
                  >
                    {isResetting ? <Loader2 className="animate-spin" size={18} /> : 'Save Changes'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        <ConfirmModal
          isOpen={!!toggleConfirmUser}
          title={toggleConfirmUser?.is_active ? 'Block User?' : 'Unblock User?'}
          message={toggleConfirmUser?.is_active
            ? `Are you sure you want to block ${toggleConfirmUser?.name}? They will lose all access immediately.`
            : `Are you sure you want to unblock ${toggleConfirmUser?.name}?`
          }
          confirmLabel={toggleConfirmUser?.is_active ? 'Block User' : 'Unblock User'}
          variant={toggleConfirmUser?.is_active ? 'danger' : 'warning'}
          onConfirm={confirmToggleUserStatus}
          onCancel={() => setToggleConfirmUser(null)}
        />
      </div>
    </div>
  );
}
