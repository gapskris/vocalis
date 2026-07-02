'use client';
import { useEffect, useState } from 'react';
import { 
  Users, 
  Search, 
  Key, 
  UserX, 
  CheckCircle2, 
  AlertCircle,
  Loader2,
  Unlock,
  Building2
} from 'lucide-react';
import { useToast } from '../../app/context/ToastContext';
import { useDesignSystem } from '../../app/context/DesignSystemContext';
import ConfirmModal from '../ConfirmModal';

interface GlobalUser {
  id: number;
  tenant_id: number;
  tenant_name: string;
  name: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

interface UsersManagementProps {
  token: string;
}

export default function UsersManagement({ token }: UsersManagementProps) {
  const { showToast } = useToast();
  const { designMode } = useDesignSystem();
  const [users, setUsers] = useState<GlobalUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [resetUser, setResetUser] = useState<GlobalUser | null>(null);
  const [tempPassword, setTempPassword] = useState('');
  const [isResetting, setIsResetting] = useState(false);
  const [toggleConfirmUser, setToggleConfirmUser] = useState<GlobalUser | null>(null);

  useEffect(() => {
    fetchUsers();
  }, [token]);

  const fetchUsers = async () => {
    try {
      setLoading(true);
      const res = await fetch('/api/proxy/api/super-admin/users?limit=100', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setUsers(data);
      }
    } catch (err) {
      console.error('Error fetching users:', err);
    } finally {
      setLoading(false);
    }
  };

  const toggleUserStatus = async (user: GlobalUser) => {
    setToggleConfirmUser(user);
  };

  const confirmToggleStatus = async () => {
    const user = toggleConfirmUser;
    setToggleConfirmUser(null);
    if (!user) return;

    try {
      const res = await fetch(`/api/proxy/api/super-admin/users/${user.id}/status`, {
        method: 'PATCH',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ is_active: !user.is_active })
      });

      if (res.ok) {
        showToast('User status updated');
        fetchUsers();
      }
    } catch (err) {
      showToast('Failed to update user');
    }
  };

  const handleResetPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resetUser || tempPassword.length < 8) return;

    setIsResetting(true);
    try {
      const res = await fetch(`/api/proxy/api/super-admin/users/${resetUser.id}/reset-password`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ new_password: tempPassword })
      });

      if (res.ok) {
        showToast(`Password reset for ${resetUser.email}`);
        setResetUser(null);
        setTempPassword('');
      } else {
        const err = await res.json();
        showToast(err.detail || 'Reset failed');
      }
    } catch (err) {
      showToast('Network error');
    } finally {
      setIsResetting(false);
    }
  };

  const filtered = users.filter(u => 
    u.name.toLowerCase().includes(searchQuery.toLowerCase()) || 
    u.email.toLowerCase().includes(searchQuery.toLowerCase()) ||
    u.tenant_name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="card-container p-6">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 mb-8">
        <h3 className="text-header-sub flex items-center gap-3">
          <Users className="text-blue-500" size={24} />
          Platform-Wide User Access
        </h3>
        <div className="relative w-full md:w-96">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500" size={18} />
          <input 
            type="text" 
            placeholder="Search by name, email, or tenant..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className={`w-full py-2.5 pl-12 pr-4 rounded-xl border transition-all outline-none text-sm
              ${designMode === 'modern' 
                ? 'bg-slate-50 border-slate-200 focus:border-blue-500/50 focus:bg-white text-slate-900' 
                : 'bg-slate-950/50 border-white/10 focus:border-blue-500/50 text-white'}`}
          />
        </div>
      </div>

      <div className={`overflow-x-auto rounded-xl border ${designMode === 'modern' ? 'border-slate-100' : 'border-white/5'}`}>
        <table className="w-full border-collapse">
          <thead>
            <tr className={designMode === 'modern' ? 'bg-slate-50' : 'bg-slate-950/50'}>
              <th className={`px-6 py-4 text-left text-label-caps ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>User / Tenant</th>
              <th className={`px-6 py-4 text-left text-label-caps ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>Role</th>
              <th className={`px-6 py-4 text-left text-label-caps ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>Status</th>
              <th className={`px-6 py-4 text-left text-label-caps ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>Joined</th>
              <th className={`px-6 py-4 text-right text-label-caps ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>Management</th>
            </tr>
          </thead>
          <tbody className={`divide-y ${designMode === 'modern' ? 'divide-slate-50' : 'divide-white/5'}`}>
            {loading ? (
              <tr>
                <td colSpan={5} className="py-24 text-center">
                  <Loader2 className="animate-spin mx-auto mb-3 text-blue-500" size={32} />
                  <span className="text-body-muted">Scanning platform directories...</span>
                </td>
              </tr>
            ) : filtered.length === 0 ? (
              <tr>
                <td colSpan={5} className="py-24 text-center">
                  <span className="text-body-muted">No users found matching your search.</span>
                </td>
              </tr>
            ) : filtered.map(u => (
              <tr key={u.id} className={`transition-colors ${designMode === 'modern' ? 'hover:bg-slate-50/50' : 'hover:bg-white/[0.02]'}`}>
                <td className="px-6 py-4">
                  <div className={`font-bold text-sm ${designMode === 'modern' ? 'text-slate-900' : 'text-white'}`}>{u.name}</div>
                  <div className="text-xs text-slate-500 mt-0.5">{u.email}</div>
                  <div className="mt-2 flex items-center gap-1.5 text-label-caps text-blue-500">
                    <Building2 size={10} /> {u.tenant_name}
                  </div>
                </td>
                <td className="px-6 py-4">
                  <span className={`text-[10px] font-black px-2 py-0.5 rounded border uppercase
                    ${designMode === 'modern' 
                      ? 'bg-slate-100 border-slate-200 text-slate-600' 
                      : 'bg-slate-800 border-white/5 text-slate-400'}`}>
                    {u.role}
                  </span>
                </td>
                <td className="px-6 py-4">
                  {u.is_active ? (
                    <span className="text-emerald-500 font-black flex items-center gap-1.5 text-[10px] uppercase tracking-wider">
                      <CheckCircle2 size={12} /> Live
                    </span>
                  ) : (
                    <span className="text-red-500 font-black flex items-center gap-1.5 text-[10px] uppercase tracking-wider">
                      <AlertCircle size={12} /> Restricted
                    </span>
                  )}
                </td>
                <td className="px-6 py-4 text-xs text-slate-500">
                  {new Date(u.created_at).toLocaleDateString()}
                </td>
                <td className="px-6 py-4 text-right">
                  <div className="flex items-center justify-end gap-1">
                    <button 
                      onClick={() => setResetUser(u)}
                      className={`p-2 rounded-lg transition-all
                        ${designMode === 'modern' 
                          ? 'hover:bg-blue-50 text-slate-400 hover:text-blue-600' 
                          : 'hover:bg-white/5 text-slate-500 hover:text-blue-400'}`}
                      title="Reset Password"
                    >
                      <Key size={16} />
                    </button>
                    <button 
                      onClick={() => toggleUserStatus(u)}
                      className={`p-2 rounded-lg transition-all ${
                        u.is_active 
                        ? (designMode === 'modern' ? 'hover:bg-red-50 text-slate-400 hover:text-red-600' : 'hover:bg-red-500/10 text-slate-500 hover:text-red-500')
                        : (designMode === 'modern' ? 'hover:bg-emerald-50 text-slate-400 hover:text-emerald-600' : 'hover:bg-emerald-500/10 text-slate-500 hover:text-emerald-400')
                      }`}
                      title={u.is_active ? "Block Account" : "Unblock Account"}
                    >
                      {u.is_active ? <UserX size={16} /> : <Unlock size={16} />}
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {resetUser && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-in fade-in duration-200">
          <div className={`border rounded-2xl w-full max-w-sm p-6 shadow-2xl relative animate-in zoom-in duration-200
            ${designMode === 'modern' ? 'bg-white border-slate-200' : 'bg-slate-900 border-white/10'}`}>
            <h4 className={`text-header-sub mb-2`}>Reset Credentials</h4>
            <p className="text-body-muted mb-6">
              Establish a new password for <span className="font-bold underline decoration-blue-500/30">{resetUser.email}</span>.
            </p>
            <form onSubmit={handleResetPassword} className="space-y-4">
              <input 
                type="password"
                placeholder="New strong password..."
                value={tempPassword}
                onChange={(e) => setTempPassword(e.target.value)}
                className={`w-full rounded-xl py-2.5 px-4 text-sm outline-none transition-all
                  ${designMode === 'modern' 
                    ? 'bg-slate-50 border border-slate-200 focus:border-blue-500 text-slate-900' 
                    : 'bg-slate-950 border border-white/10 focus:border-blue-500/50 text-white'}`}
                required
                autoFocus
              />
              <div className="flex gap-3 pt-2">
                <button 
                  type="button" 
                  onClick={() => { setResetUser(null); setTempPassword(''); }}
                  className={`flex-1 py-2 text-sm font-bold transition-colors ${designMode === 'modern' ? 'text-slate-400 hover:text-slate-900' : 'text-slate-500 hover:text-white'}`}
                >
                  Discard
                </button>
                <button 
                  type="submit"
                  disabled={isResetting || tempPassword.length < 8}
                  className="flex-1 bg-blue-600 hover:bg-blue-500 text-white py-2 rounded-xl text-sm font-bold transition-all disabled:opacity-50"
                >
                  {isResetting ? 'Processing...' : 'Overwrite'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmModal
        isOpen={!!toggleConfirmUser}
        title={toggleConfirmUser?.is_active ? 'Deactivate User?' : 'Activate User?'}
        message={`Are you sure you want to ${toggleConfirmUser?.is_active ? 'DEACTIVATE' : 'ACTIVATE'} ${toggleConfirmUser?.name}? This will affect their ability to access the platform.`}
        confirmLabel={toggleConfirmUser?.is_active ? 'Deactivate' : 'Activate'}
        variant={toggleConfirmUser?.is_active ? 'danger' : 'warning'}
        onConfirm={confirmToggleStatus}
        onCancel={() => setToggleConfirmUser(null)}
      />
    </div>
  );
}
