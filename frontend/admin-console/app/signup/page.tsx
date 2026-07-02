'use client';
import { useState } from 'react';
import Link from 'next/link';
import { useAuth } from '../context/AuthContext';
import { useRouter } from 'next/navigation';
import { UserPlus, User, Building, Mail, Lock, ShieldCheck, Sparkles, ChevronRight } from 'lucide-react';

export default function SignupPage() {
  const [name, setName] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const { signup } = useAuth();
  const router = useRouter();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    
    if (!name || !companyName || !email || !password || !confirmPassword) {
      setError('All synchronization fields are mandatory');
      return;
    }
    if (password !== confirmPassword) {
      setError('Encryption keys do not match');
      return;
    }
    
    const result = await signup(name, email, password, companyName);
    if (result.success) {
      router.push('/dashboard');
    } else {
      setError(result.error || 'Account initialization failed');
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center p-6 bg-[#02040a] relative overflow-hidden">
      
      {/* Dynamic Background Accents */}
      <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] bg-blue-600/10 rounded-full blur-[120px] animate-pulse"></div>
      <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-indigo-600/10 rounded-full blur-[100px]"></div>

      <div className="w-full max-w-lg z-10 animate-in fade-in zoom-in-95 duration-700">
        
        {/* Branding Header */}
        <div className="text-center mb-10">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-blue-600 glow-cobalt text-white mb-6 transform hover:rotate-12 transition-transform duration-500">
            <span className="text-2xl font-black">V</span>
          </div>
          <h1 className="text-4xl font-black tracking-tighter text-white mb-2">Vocalis</h1>
          <p className="text-[10px] font-black uppercase tracking-[0.4em] text-blue-400">Request Node Entry</p>
        </div>

        {/* Signup Card */}
        <div className="glass-obsidian rounded-[2.5rem] p-10 border border-white/5 shadow-2xl">
          <div className="mb-8">
            <h2 className="text-xl font-bold text-white mb-1">Initialize Node</h2>
            <p className="text-xs text-slate-500 font-medium">Register your entity on the institutional AI grid.</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div className="space-y-2">
                <label className="text-[10px] font-black uppercase tracking-widest text-slate-500 flex items-center gap-2 px-1">
                  <User size={12} className="text-blue-500" /> Operator Name
                </label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="John Doe"
                  className="w-full h-12 bg-white/5 border border-white/5 rounded-2xl px-5 text-sm font-bold text-white focus:outline-none focus:border-blue-500/50 focus:bg-white/[0.08] transition-all placeholder:text-slate-700"
                  required
                />
              </div>
              <div className="space-y-2">
                <label className="text-[10px] font-black uppercase tracking-widest text-slate-500 flex items-center gap-2 px-1">
                  <Building size={12} className="text-blue-500" /> Legal Entity
                </label>
                <input
                  type="text"
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  placeholder="Acme Corp"
                  className="w-full h-12 bg-white/5 border border-white/5 rounded-2xl px-5 text-sm font-bold text-white focus:outline-none focus:border-blue-500/50 focus:bg-white/[0.08] transition-all placeholder:text-slate-700"
                  required
                />
              </div>
            </div>

            <div className="space-y-2">
              <label className="text-[10px] font-black uppercase tracking-widest text-slate-500 flex items-center gap-2 px-1">
                <Mail size={12} className="text-blue-500" /> Network Email
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="operator@nexus.vocalis.ai"
                className="w-full h-12 bg-white/5 border border-white/5 rounded-2xl px-5 text-sm font-bold text-white focus:outline-none focus:border-blue-500/50 focus:bg-white/[0.08] transition-all placeholder:text-slate-700"
                required
              />
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div className="space-y-2">
                <label className="text-[10px] font-black uppercase tracking-widest text-slate-500 flex items-center gap-2 px-1">
                  <Lock size={12} className="text-blue-500" /> Access Key
                </label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full h-12 bg-white/5 border border-white/5 rounded-2xl px-5 text-sm font-bold text-white focus:outline-none focus:border-blue-500/50 focus:bg-white/[0.08] transition-all placeholder:text-slate-700"
                  required
                />
              </div>
              <div className="space-y-2">
                <label className="text-[10px] font-black uppercase tracking-widest text-slate-500 flex items-center gap-2 px-1">
                  <Lock size={12} className="text-blue-500" /> Confirm Key
                </label>
                <input
                  type="password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full h-12 bg-white/5 border border-white/5 rounded-2xl px-5 text-sm font-bold text-white focus:outline-none focus:border-blue-500/50 focus:bg-white/[0.08] transition-all placeholder:text-slate-700"
                  required
                />
              </div>
            </div>

            {error && (
              <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/20 text-red-500 text-[10px] font-black uppercase tracking-widest text-center animate-shake">
                {error}
              </div>
            )}

            <button 
              type="submit" 
              className="w-full h-14 bg-blue-600 hover:bg-blue-500 text-white rounded-2xl text-xs font-black uppercase tracking-[0.2em] transition-all shadow-xl shadow-blue-600/20 active:scale-[0.98] flex items-center justify-center gap-3"
            >
              Request Access <ChevronRight size={16} />
            </button>
          </form>

          <div className="mt-10 pt-8 border-t border-white/5 text-center">
            <p className="text-xs text-slate-500 font-bold">
              Existing node operator? {' '}
              <Link href="/login" className="text-blue-400 hover:text-white transition-colors">
                Portal Login
              </Link>
            </p>
          </div>
        </div>

        {/* Footer Security Badge */}
        <div className="mt-8 flex items-center justify-center gap-4 opacity-30">
          <div className="flex items-center gap-2 grayscale hover:grayscale-0 transition-all cursor-default">
            <ShieldCheck size={14} className="text-blue-400" />
            <span className="text-[9px] font-black uppercase tracking-widest text-white">Secure Grid</span>
          </div>
          <div className="w-1 h-1 bg-white/20 rounded-full"></div>
          <div className="flex items-center gap-2 grayscale hover:grayscale-0 transition-all cursor-default">
            <Sparkles size={14} className="text-blue-400" />
            <span className="text-[9px] font-black uppercase tracking-widest text-white">Vocalis Institutional</span>
          </div>
        </div>

      </div>
    </div>
  );
}
