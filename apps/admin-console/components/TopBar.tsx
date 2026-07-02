'use client';
import { Bell, Search, Command } from 'lucide-react';
import { useAuth } from '../app/context/AuthContext';

export default function TopBar() {
  const { logout } = useAuth();

  return (
    <div className="h-20 w-full flex items-center justify-between px-8 z-40 bg-transparent">
      {/* Search Input Palette */}
      <div className="flex-1 max-w-md">
        <div className="relative group">
          <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
            <Search className="h-4 w-4 text-gray-500 group-focus-within:text-blue-500 transition-colors" />
          </div>
          <input
            type="text"
            className="block w-full pl-10 pr-12 py-2.5 bg-white/5 border border-white/10 rounded-xl leading-5 text-gray-300 placeholder-gray-500 focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500 sm:text-sm transition-all backdrop-blur-md"
            placeholder="Search agents, analytics or audits..."
          />
          <div className="absolute inset-y-0 right-0 flex py-1.5 pr-3 pointer-events-none">
            <kbd className="inline-flex items-center border border-white/20 rounded px-1.5 font-sans text-xs text-gray-500 gap-1">
              <Command size={10} /> K
            </kbd>
          </div>
        </div>
      </div>

      <div className="flex items-center gap-6">
        <div className="flex items-center gap-3">
          <button className="px-5 py-2 text-sm bg-blue-600 font-semibold text-white rounded-xl hover:bg-blue-700 transition-all glow-cobalt active:scale-95">
            + Create
          </button>
          <button className="px-5 py-2 text-sm bg-white/5 border border-white/10 font-semibold text-gray-300 rounded-xl hover:bg-white/10 transition-all hover:text-white active:scale-95">
            Install
          </button>
        </div>

        <div className="h-8 w-[1px] bg-white/10"></div>

        <div className="flex items-center gap-4">
          <button className="p-2 text-gray-400 hover:text-white transition-colors relative">
            <Bell size={20} />
            <span className="absolute top-2 right-2 w-2 h-2 bg-blue-500 rounded-full animate-pulse border-2 border-black"></span>
          </button>
          
          <button onClick={logout} className="flex items-center gap-2 px-1 py-1 rounded-full bg-white/5 border border-white/10 hover:bg-white/10 transition-all group text-left">
            <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-blue-600 to-indigo-600 flex items-center justify-center text-xs font-bold text-white uppercase tracking-tighter">
              AD
            </div>
            <span className="pr-2 text-xs font-medium text-gray-400 group-hover:text-white transition-colors">Logout</span>
          </button>
        </div>
      </div>
    </div>
  );
}

