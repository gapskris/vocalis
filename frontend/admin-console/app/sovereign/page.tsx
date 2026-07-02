"use client";

import React, { useState, useEffect } from 'react';
import { Shield, Activity, Globe, Zap, AlertTriangle, CheckCircle } from 'lucide-react';

export default function SovereignDashboard() {
  const [activeTab, setActiveTab] = useState('overview');

  return (
    <div className="min-h-screen bg-[#0f172a] text-slate-200 p-8 font-sans">
      {/* Premium Glassmorphic Header */}
      <div className="flex justify-between items-center mb-12 p-6 rounded-3xl bg-slate-800/40 border border-slate-700/50 backdrop-blur-xl shadow-2xl">
        <div>
          <h1 className="text-4xl font-extrabold tracking-tight bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent">
            V2 Sovereign Hub
          </h1>
          <p className="text-slate-400 mt-1 font-medium italic">Institutional-Elite Data Sovereignty & Audit Oversight</p>
        </div>
        <div className="flex gap-4">
          <div className="flex items-center gap-2 px-4 py-2 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-sm font-bold">
            <Shield size={16} /> UNTOUCHABLE PEAK
          </div>
          <div className="flex items-center gap-2 px-4 py-2 rounded-full bg-blue-500/10 border border-blue-500/20 text-blue-400 text-sm font-bold">
            <Globe size={16} /> FRANKFURT-1 RESIDENCY
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
        {/* Navigation Sidebar */}
        <div className="space-y-4">
          {['overview', 'guardians', 'residency', 'whisper'].map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`w-full text-left px-6 py-4 rounded-2xl transition-all duration-300 font-bold capitalize ${
                activeTab === tab 
                ? 'bg-blue-600 text-white shadow-lg shadow-blue-900/50 scale-105' 
                : 'bg-slate-800/50 text-slate-400 hover:bg-slate-700/50 border border-slate-700/30'
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        {/* Main Content Area */}
        <div className="lg:col-span-3 space-y-8">
          {activeTab === 'overview' && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 animate-in fade-in slide-in-from-bottom-4">
              <div className="p-8 rounded-3xl bg-slate-800/40 border border-slate-700/50 backdrop-blur-md">
                <div className="flex items-center gap-4 mb-6">
                  <div className="p-3 rounded-xl bg-cyan-500/10 text-cyan-400"><Activity size={24} /></div>
                  <h2 className="text-xl font-bold">V2 Vector Sharding</h2>
                </div>
                <div className="space-y-4">
                  <div className="flex justify-between items-center text-sm">
                    <span className="text-slate-400">Collection ID:</span>
                    <span className="font-mono text-cyan-300">tenant_7782_v2</span>
                  </div>
                  <div className="flex justify-between items-center text-sm">
                    <span className="text-slate-400">Physical Isolation:</span>
                    <span className="text-emerald-400 font-bold">VERIFIED</span>
                  </div>
                  <div className="w-full bg-slate-900/50 rounded-full h-2 mt-4">
                    <div className="bg-cyan-500 h-2 rounded-full w-[85%] shadow-[0_0_10px_rgba(6,182,212,0.5)]"></div>
                  </div>
                </div>
              </div>

              <div className="p-8 rounded-3xl bg-slate-800/40 border border-slate-700/50 backdrop-blur-md">
                <div className="flex items-center gap-4 mb-6">
                  <div className="p-3 rounded-xl bg-amber-500/10 text-amber-400"><Zap size={24} /></div>
                  <h2 className="text-xl font-bold">Fidelity Index</h2>
                </div>
                <div className="text-5xl font-black text-white mb-2">99.2<span className="text-2xl text-slate-500 font-medium">%</span></div>
                <p className="text-slate-400 text-sm font-medium">Statutory harvesting accuracy across 4 languages.</p>
              </div>
            </div>
          )}

          {activeTab === 'guardians' && (
            <div className="p-8 rounded-3xl bg-slate-800/40 border border-slate-700/50 backdrop-blur-md animate-in zoom-in-95">
              <div className="flex justify-between items-center mb-8">
                <h2 className="text-2xl font-bold flex items-center gap-3">
                  <Shield className="text-blue-400" /> Audit Guardian Signals
                </h2>
                <span className="px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-400 text-xs font-bold border border-emerald-500/20">
                  SCANNING...
                </span>
              </div>
              <div className="space-y-4">
                <div className="p-4 rounded-2xl bg-amber-500/5 border border-amber-500/20 flex gap-4 items-start">
                  <AlertTriangle className="text-amber-500 shrink-0" size={20} />
                  <div>
                    <p className="text-sm font-bold text-amber-200">Fidelity Anomaly Detected (Trace: 4421)</p>
                    <p className="text-xs text-slate-400 mt-1">Confidence dropped below 0.95 during Spanish statutory query.</p>
                    <button className="mt-3 px-3 py-1 bg-amber-500/20 hover:bg-amber-500/30 text-amber-400 rounded-lg text-xs font-bold transition-all">
                      Trigger Self-Heal
                    </button>
                  </div>
                </div>
                <div className="p-4 rounded-2xl bg-emerald-500/5 border border-emerald-500/20 flex gap-4 items-start">
                  <CheckCircle className="text-emerald-500 shrink-0" size={20} />
                  <div>
                    <p className="text-sm font-bold text-emerald-200">PII Shield Verified</p>
                    <p className="text-xs text-slate-400 mt-1">100% of sensitive entities redacted in the last 24 hours.</p>
                  </div>
                </div>
              </div>
            </div>
          )}
          
          {/* Placeholder for other tabs */}
          {['residency', 'whisper'].includes(activeTab) && (
            <div className="p-12 text-center rounded-3xl bg-slate-800/40 border border-slate-700/50 italic text-slate-500 font-medium">
              Architectural reification for <span className="text-blue-400 font-bold">{activeTab}</span> dashboard in progress...
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
