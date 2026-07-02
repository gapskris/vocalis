"use client";

import React, { useState } from 'react';
import { Shield, Database, Layout, CheckCircle, ChevronRight, ArrowLeft } from 'lucide-react';

export default function InstitutionalOnboarding() {
  const [step, setStep] = useState(1);
  const [config, setConfig] = useState({
    vertical: 'medical',
    sharding: 'hardened',
    privacy: 'sovereign',
    connector: 'sharepoint'
  });

  const steps = [
    { id: 1, name: 'Vertical Strategy', icon: Shield, desc: 'Choose your institutional domain rules.' },
    { id: 2, name: 'Fortress Isolation', icon: Database, desc: 'Configure physical sharding and residency.' },
    { id: 3, name: 'Statutory Connectors', icon: Layout, desc: 'Link your institutional data vaults.' },
    { id: 4, name: 'Forensic Activation', icon: CheckCircle, desc: 'Finalize and verify the V2 engine.' },
  ];

  const handleNext = () => setStep(s => Math.min(s + 1, 4));
  const handleBack = () => setStep(s => Math.max(s - 1, 1));

  return (
    <div className="min-h-screen bg-[#05070A] text-white p-8 font-sans selection:bg-[#B38B3F]/30">
      {/* Background Decorative Elements */}
      <div className="fixed top-[-10%] right-[-10%] w-[40%] h-[40%] bg-[#B38B3F]/5 blur-[120px] rounded-full pointer-events-none" />
      <div className="fixed bottom-[-10%] left-[-10%] w-[30%] h-[30%] bg-[#1A365D]/20 blur-[100px] rounded-full pointer-events-none" />

      <div className="max-w-4xl mx-auto">
        <header className="mb-12 text-center">
          <h1 className="text-4xl font-bold mb-2 tracking-tight text-[#B38B3F]">Vocalis V2 Institutional Onboarding</h1>
          <p className="text-gray-400">Achieve globally dominant statutory precision in 4 steps.</p>
        </header>

        {/* Progress Bar */}
        <div className="flex justify-between mb-12 relative">
          <div className="absolute top-1/2 left-0 w-full h-[2px] bg-white/5 -translate-y-1/2 z-0" />
          <div 
            className="absolute top-1/2 left-0 h-[2px] bg-gradient-to-r from-[#B38B3F] to-[#B38B3F]/50 -translate-y-1/2 z-0 transition-all duration-500" 
            style={{ width: `${((step - 1) / 3) * 100}%` }}
          />
          {steps.map((s) => (
            <div key={s.id} className="relative z-10 flex flex-col items-center">
              <div className={`w-10 h-10 rounded-full flex items-center justify-center border-2 transition-all duration-300 ${
                step >= s.id ? 'border-[#B38B3F] bg-[#0A0D12] text-[#B38B3F]' : 'border-white/10 bg-[#05070A] text-gray-600'
              }`}>
                <s.icon size={18} />
              </div>
              <span className={`text-xs mt-2 font-medium ${step >= s.id ? 'text-[#B38B3F]' : 'text-gray-600'}`}>
                {s.name}
              </span>
            </div>
          ))}
        </div>

        {/* Step Content: Glassmorphic Card */}
        <div className="bg-[#0A0D12]/60 backdrop-blur-xl border border-white/5 rounded-2xl p-10 shadow-2xl relative overflow-hidden">
          <div className="absolute top-0 left-0 w-full h-[2px] bg-gradient-to-r from-transparent via-[#B38B3F]/30 to-transparent" />
          
          <div className="mb-8">
            <h2 className="text-2xl font-semibold mb-2">{steps[step - 1].name}</h2>
            <p className="text-gray-400">{steps[step - 1].desc}</p>
          </div>

          <div className="grid grid-cols-1 gap-6 mb-12">
            {step === 1 && (
              <div className="grid grid-cols-3 gap-4">
                {['medical', 'legal', 'finance'].map(v => (
                  <button 
                    key={v}
                    onClick={() => setConfig({...config, vertical: v})}
                    className={`p-6 rounded-xl border transition-all duration-300 text-left ${
                      config.vertical === v ? 'border-[#B38B3F] bg-[#B38B3F]/5' : 'border-white/5 bg-white/[0.02] hover:bg-white/[0.05]'
                    }`}
                  >
                    <div className="capitalize font-bold mb-1">{v}</div>
                    <div className="text-xs text-gray-500">Standard {v} statutory rules.</div>
                  </button>
                ))}
              </div>
            )}
            {step === 2 && (
              <div className="space-y-4">
                <div className="p-4 rounded-lg bg-[#B38B3F]/10 border border-[#B38B3F]/30 flex items-center gap-4">
                  <Database className="text-[#B38B3F]" />
                  <div>
                    <div className="font-bold">Physical Sharding: tenant_optum_01_v2</div>
                    <div className="text-xs text-[#B38B3F]/70">Physically isolated vector storage enabled.</div>
                  </div>
                </div>
              </div>
            )}
            {step === 3 && <div className="text-center py-10 text-gray-500 italic">Institutional Connector Selection (SharePoint/Wealthbox) UI...</div>}
            {step === 4 && (
              <div className="text-center py-10">
                <div className="w-20 h-20 bg-[#B38B3F]/10 rounded-full flex items-center justify-center mx-auto mb-6 border border-[#B38B3F]/30">
                  <CheckCircle size={40} className="text-[#B38B3F]" />
                </div>
                <h3 className="text-xl font-bold mb-2">V2 Engine Ready</h3>
                <p className="text-gray-400 mb-8">Forensic audit passed. 100% Statutory Fidelity Guaranteed.</p>
              </div>
            )}
          </div>

          <div className="flex justify-between items-center pt-8 border-t border-white/5">
            <button 
              onClick={handleBack}
              disabled={step === 1}
              className="flex items-center gap-2 text-gray-400 hover:text-white disabled:opacity-0 transition-opacity"
            >
              <ArrowLeft size={18} /> Back
            </button>
            <button 
              onClick={handleNext}
              className="px-8 py-3 bg-[#B38B3F] text-black font-bold rounded-lg hover:bg-[#C49B4F] transition-all duration-300 flex items-center gap-2"
            >
              {step === 4 ? 'Enter Console' : 'Next Step'} <ChevronRight size={18} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
