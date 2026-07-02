'use client';
import { Bell, Menu, Plus, Zap, User, LogOut } from 'lucide-react';
import { useAuth } from '../app/context/AuthContext';
import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import ProfileModal from './ProfileModal';
import { useDesignSystem } from '../app/context/DesignSystemContext';
import { InstitutionalSeal } from './vocalis/Branding';

export default function TopBar({ onMenuClick }: { onMenuClick?: () => void }) {
  const { theme } = useDesignSystem();
  const { logout, user } = useAuth();
  const router = useRouter();
  const [isProfileOpen, setIsProfileOpen] = useState(false);

  return (
    <div className="h-20 backdrop-blur-3xl border-b border-white/5 flex items-center justify-center transition-all duration-500 sticky top-0 z-[60] bg-[#02040a]/80">
      <div className="max-w-7xl mx-auto w-full flex items-center justify-between px-8 lg:px-12 gap-4">
        
        {/* Left: Mobile Menu & Status */}
        <div className="flex items-center gap-6">
          <button 
            onClick={onMenuClick}
            className="md:hidden p-2.5 rounded-xl transition-all text-slate-400 hover:bg-white/5 hover:text-white"
          >
            <Menu size={20} />
          </button>
          
          <div className="hidden sm:flex items-center gap-4">
            <InstitutionalSeal />
            <div className="w-px h-8 bg-white/10 mx-2"></div>
            <div className="flex flex-col">
              <div className="flex items-center gap-2 mb-1">
                <span className="text-[10px] font-black text-blue-400 uppercase tracking-[0.2em] leading-none">Grid Node: Alpha</span>
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 shadow-[0_0_10px_rgba(16,185,129,0.6)] animate-pulse"></span>
              </div>
              <span className="text-[10px] font-black uppercase tracking-widest text-slate-400">
                Institutional Grid: <span className="text-emerald-400">Synchronized</span>
              </span>
            </div>
          </div>
        </div>

        {/* Right: Actions & Profile */}
        <div className="flex items-center gap-3">
          
          <div className="hidden lg:flex items-center gap-4 mr-4">
             {user && (
              <div className="flex flex-col items-end">
                <span className="text-xs font-black tracking-tight text-white">
                  {user.name}
                </span>
                <span className="text-[9px] font-black uppercase tracking-[0.1em] text-blue-400">
                  {user.role === 'super_admin' ? 'Elite Admin' : 'Node Operator'}
                </span>
              </div>
             )}
          </div>

          <button
            className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white px-5 py-2.5 rounded-xl text-xs font-bold transition-all shadow-xl shadow-blue-600/20 active:scale-95"
            onClick={() => router.push('/assistant')}
          >
            <Plus size={16} />
            <span className="hidden sm:inline">New Assistant</span>
          </button>

          <div className="h-8 w-px mx-2 bg-white/10"></div>

          <button 
            className="p-2.5 rounded-xl transition-all text-slate-400 hover:bg-white/5 hover:text-white"
            title="Notifications"
          >
            <Bell size={20} />
          </button>

          <div className="group relative">
            <button
              onClick={() => setIsProfileOpen(true)}
              className="w-10 h-10 rounded-2xl bg-gradient-to-br from-blue-600/20 to-indigo-600/20 p-[1px] transition-all hover:scale-105 active:scale-95"
            >
              <div className="w-full h-full rounded-2xl flex items-center justify-center font-black text-xs bg-[#02040a] text-blue-400">
                {(user?.name || user?.email || "?").charAt(0).toUpperCase()}
              </div>
            </button>
          </div>

          <button
            onClick={logout}
            className="ml-2 p-2.5 rounded-xl transition-all text-slate-500 hover:bg-red-500/10 hover:text-red-400"
            title="Logout"
          >
            <LogOut size={20} />
          </button>
        </div>
      </div>

      <ProfileModal isOpen={isProfileOpen} onClose={() => setIsProfileOpen(false)} />
    </div>
  );
}
