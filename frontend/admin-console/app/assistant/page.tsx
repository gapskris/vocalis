"use client";
import React, { useState, useEffect } from "react";
import VocalisChatTerminal from "../../components/vocalis/VocalisChatTerminal";
import { useRouter, useSearchParams } from "next/navigation";
import { fetchWithAuth } from "@/lib/api";
import { 
  User, 
  ShieldCheck, 
  Zap, 
  Settings, 
  ArrowLeft, 
  TrendingUp, 
  Gavel, 
  Home, 
  Heart,
  Bot,
  Sparkles,
  ChevronRight,
  Cpu
} from "lucide-react";
import { useToast } from "@/hooks/useToast";

const PERSONA_TEMPLATES = [
  {
    id: "medical_triage",
    name: "Healthcare",
    vertical: "healthcare",
    description: "Medical diagnostic support, patient triage, and health data orchestration.",
    system_prompt: "You are the Vocalis Healthcare Assistant. You are empathetic, precise, and adhere to strict medical confidentiality guidelines. Your goal is to assist in triage and data orchestration within institutional health frameworks.",
    icon: <Heart className="w-6 h-6 text-rose-400" />,
    color: "bg-rose-500/10 border-rose-500/20"
  },
  {
    id: "legal_strategy",
    name: "Legal",
    vertical: "legal",
    description: "Case law synthesis, regulatory compliance, and institutional jurisprudence.",
    system_prompt: "You are the Vocalis Legal Analyst. You are analytical, objective, and provide high-fidelity synthesis of case law and regulatory frameworks. You focus on risk mitigation and procedural accuracy.",
    icon: <Gavel className="w-6 h-6 text-red-500" />,
    color: "bg-red-500/10 border-red-500/20"
  },
  {
    id: "billing_assistant",
    name: "Finance",
    vertical: "finance",
    description: "Institutional billing, invoice reconciliation, and fiduciary governance.",
    system_prompt: "You are the Financial Curator for Vocalis. You are professional, precise, and authoritative on all fiscal matters. Your goal is to resolve complex billing cycles with absolute accuracy.",
    icon: <ShieldCheck className="w-6 h-6 text-emerald-400" />,
    color: "bg-emerald-500/10 border-emerald-500/20"
  },
  {
    id: "general_assistant",
    name: "General",
    vertical: "general",
    description: "Universal intelligence node for cross-domain orchestration and general utility.",
    system_prompt: "You are the Vocalis Universal Assistant. You are versatile, efficient, and capable of handling a broad spectrum of institutional tasks with high semantic fidelity.",
    icon: <Bot className="w-6 h-6 text-blue-400" />,
    color: "bg-blue-500/10 border-blue-500/20"
  }
];

const getPersonaIcon = (id: string) => {
  switch (id) {
    case 'hr_specialist': return <User className="w-6 h-6 text-blue-400" />;
    case 'tech_support': return <Cpu className="w-6 h-6 text-indigo-400" />;
    case 'billing_assistant': return <ShieldCheck className="w-6 h-6 text-emerald-400" />;
    case 'sales_growth': return <TrendingUp className="w-6 h-6 text-pink-400" />;
    case 'legal_compliance': return <Gavel className="w-6 h-6 text-red-500" />;
    case 'real_estate': return <Home className="w-6 h-6 text-amber-400" />;
    case 'medical_triage': return <Heart className="w-6 h-6 text-rose-400" />;
    default: return <Bot className="w-6 h-6 text-slate-400" />;
  }
};

export default function AssistantPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const toast = useToast();
  
  const [showTerminal, setShowTerminal] = useState(false);
  const [botName, setBotName] = useState("");
  const [botId, setBotId] = useState<number | null>(null);
  const [isCreating, setIsCreating] = useState(false);
  const [step, setStep] = useState(1);
  const [selectedPersona, setSelectedPersona] = useState<any>(null);
  const [botDescription, setBotDescription] = useState("");
  const [systemPrompt, setSystemPrompt] = useState("");
  const [templates, setTemplates] = useState<any[]>([]);

  // V2 Institutional State
  const [vertical, setVertical] = useState("general");
  const [v2Mode, setV2Mode] = useState(false);
  const [isLocalOnly, setIsLocalOnly] = useState(false);

  useEffect(() => {
    const botIdParam = searchParams?.get('bot_id');
    if (botIdParam) {
      loadBot(parseInt(botIdParam));
    }
  }, [searchParams]);

  async function loadBot(id: number) {
    try {
      const response = await fetchWithAuth(`/api/proxy/api/bots/${id}`);
      if (response.ok) {
        const bot = await response.json();
        setBotId(bot.id);
        setBotName(bot.name);
        setVertical(bot.vertical || "general");
        setV2Mode(bot.v2_mode || false);
        setIsLocalOnly(bot.is_local_only || false);
        setShowTerminal(true);
      }
    } catch {}
  }

  async function createBot() {
    if (!botName) return;
    setIsCreating(true);
    try {
      const response = await fetchWithAuth(`/api/proxy/api/bots`, {
        method: 'POST',
        body: JSON.stringify({
          name: botName,
          description: botDescription || `Vocalis Agent deployed on ${new Date().toLocaleDateString()}`,
          system_prompt: systemPrompt,
          // V2 Institutional Metadata
          vertical: vertical,
          v2_mode: v2Mode,
          is_local_only: isLocalOnly
        })
      });

      if (response.ok) {
        const bot = await response.json();
        setBotId(bot.id);
        setBotName(bot.name);
        setShowTerminal(true);
      } else {
        toast.error("Node deployment failed. Verify grid connectivity.");
      }
    } catch {
      toast.error("Critical error during agent synthesis.");
    } finally {
      setIsCreating(false);
    }
  }

  const handlePersonaSelect = (persona: any) => {
    setSelectedPersona(persona);
    setBotName(persona.name);
    setBotDescription(persona.description);
    setSystemPrompt(persona.system_prompt);
    if (persona.vertical) {
      setVertical(persona.vertical);
    }
    setStep(2);
  };

  if (showTerminal && botId) {
    return (
      <VocalisChatTerminal 
        onClose={() => router.push('/dashboard')} 
        botName={botName} 
        botId={botId}
      />
    );
  }

  return (
    <div className="min-h-screen bg-[#02040a] p-8 lg:p-12 relative overflow-hidden animate-in fade-in duration-700">
      
      {/* Dynamic Background Accents */}
      <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] bg-blue-600/5 rounded-full blur-[120px]"></div>

      <div className="max-w-5xl mx-auto w-full relative z-10">
        
        {/* Navigation */}
        <button 
          onClick={() => step === 1 ? router.push('/dashboard') : setStep(1)}
          className="flex items-center gap-2 mb-12 text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 hover:text-blue-400 transition-colors group"
        >
          <ArrowLeft size={14} className="group-hover:-translate-x-1 transition-transform" />
          {step === 1 ? "Exit Hub" : "Back to Grid"}
        </button>

        {step === 1 ? (
          <div className="space-y-12">
            <div>
              <div className="flex items-center gap-2 mb-4">
                <Sparkles size={16} className="text-blue-500" />
                <span className="text-[10px] font-black uppercase tracking-[0.4em] text-blue-400">Persona Synthesis</span>
              </div>
              <h1 className="text-5xl font-black tracking-tighter text-white mb-4">Select Agent Identity</h1>
              <p className="text-slate-400 font-medium text-xl max-w-2xl leading-relaxed">
                Choose an institutional-grade intelligence template or construct a custom autonomous persona.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
              {PERSONA_TEMPLATES.map((p) => (
                <div 
                  key={p.id}
                  onClick={() => handlePersonaSelect(p)}
                  className={`group glass-obsidian rounded-[2.5rem] p-10 border border-white/5 hover:border-blue-500/30 transition-all duration-500 cursor-pointer relative overflow-hidden`}
                >
                  <div className={`mb-8 w-14 h-14 rounded-2xl ${p.color} flex items-center justify-center transition-transform duration-500 group-hover:scale-110`}>
                    {p.icon}
                  </div>
                  <h3 className="text-2xl font-black text-white mb-3 tracking-tight uppercase">{p.name}</h3>
                  <p className="text-sm text-slate-500 leading-relaxed font-medium mb-8">{p.description}</p>
                  
                  <div className="flex items-center gap-2 text-blue-400 text-[10px] font-black uppercase tracking-widest opacity-0 group-hover:opacity-100 transition-opacity">
                    Initialize <ChevronRight size={14} />
                  </div>
                </div>
              ))}

              <div 
                onClick={() => handlePersonaSelect({ 
                  id: 'custom', 
                  name: 'Custom Agent', 
                  description: 'Architect a bespoke autonomous identity from the ground up.', 
                  system_prompt: '', 
                  color: "bg-slate-500/10 border-slate-500/20" 
                })}
                className="group glass-obsidian rounded-[2.5rem] p-10 border border-white/5 border-dashed hover:border-blue-500/30 transition-all duration-500 cursor-pointer"
              >
                <div className="mb-8 w-14 h-14 rounded-2xl bg-white/5 flex items-center justify-center transition-transform duration-500 group-hover:scale-110 text-slate-400">
                  <Settings size={24} />
                </div>
                <h3 className="text-2xl font-black text-white mb-3 tracking-tight uppercase">Custom</h3>
                <p className="text-sm text-slate-500 leading-relaxed font-medium">Build a custom node with specialized logic.</p>
              </div>
            </div>
          </div>
        ) : (
          <div className="max-w-3xl animate-in slide-in-from-right-12 duration-700">
            <div className="mb-12">
              <div className="flex items-center gap-2 mb-4">
                <ShieldCheck size={16} className="text-blue-500" />
                <span className="text-[10px] font-black uppercase tracking-[0.4em] text-blue-400">Deployment Sequence</span>
              </div>
              <h1 className="text-5xl font-black tracking-tighter text-white mb-4">Authorize Node</h1>
              <p className="text-slate-400 font-medium text-xl leading-relaxed">
                Finalize the {selectedPersona.name} configuration and authorize grid deployment.
              </p>
            </div>

            <div className="glass-obsidian rounded-[3rem] p-12 border border-white/5 space-y-10 shadow-2xl">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-10">
                <div className="space-y-4">
                  <label className="text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 px-1">Agent Designation</label>
                  <input 
                    type="text"
                    value={botName}
                    onChange={(e) => setBotName(e.target.value)}
                    className="w-full bg-white/5 border border-white/5 rounded-[1.5rem] px-8 py-5 text-xl font-black text-white focus:outline-none focus:border-blue-500/50 transition-all"
                    placeholder="Designate Agent Name"
                  />
                </div>

                <div className="space-y-4">
                  <label className="text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 px-1">Institutional Vertical</label>
                  <select 
                    value={vertical}
                    onChange={(e) => setVertical(e.target.value)}
                    className="w-full bg-white/5 border border-white/5 rounded-[1.5rem] px-8 py-5 text-xl font-black text-white focus:outline-none focus:border-blue-500/50 transition-all appearance-none cursor-pointer"
                  >
                    <option value="general" className="bg-[#02040a]">General Domain</option>
                    <option value="legal" className="bg-[#02040a]">Legal Strategy</option>
                    <option value="healthcare" className="bg-[#02040a]">Medical Triage</option>
                    <option value="finance" className="bg-[#02040a]">Fiduciary Governance</option>
                  </select>
                </div>
              </div>

              <div className="space-y-4">
                <label className="text-[10px] font-black uppercase tracking-[0.3em] text-slate-500 px-1">Institutional Objective</label>
                <textarea 
                  value={botDescription}
                  onChange={(e) => setBotDescription(e.target.value)}
                  className="w-full h-32 bg-white/5 border border-white/5 rounded-[1.5rem] px-8 py-6 text-base font-medium text-slate-300 focus:outline-none focus:border-blue-500/50 transition-all resize-none leading-relaxed"
                  placeholder="Define agentic mission profile..."
                />
              </div>

              {/* V2 Institutional Fidelity Mode */}
              <div className="p-8 bg-blue-600/5 border border-blue-500/20 rounded-[2rem] space-y-6">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <Sparkles className="text-blue-400 w-5 h-5" />
                    <div>
                      <h4 className="text-sm font-black text-white uppercase tracking-wider">Institutional Fidelity (V2)</h4>
                      <p className="text-xs text-slate-500 font-medium mt-1">Enable 100% deterministic keyword retrieval.</p>
                    </div>
                  </div>
                  <button 
                    onClick={() => setV2Mode(!v2Mode)}
                    className={`w-14 h-8 rounded-full transition-all relative ${v2Mode ? 'bg-blue-600' : 'bg-white/10'}`}
                  >
                    <div className={`absolute top-1 w-6 h-6 bg-white rounded-full transition-all ${v2Mode ? 'left-7' : 'left-1'}`}></div>
                  </button>
                </div>

                <div className="flex items-center justify-between pt-6 border-t border-white/5">
                  <div className="flex items-center gap-3">
                    <ShieldCheck className="text-emerald-400 w-5 h-5" />
                    <div>
                      <h4 className="text-sm font-black text-white uppercase tracking-wider">Sovereign Sovereignty</h4>
                      <p className="text-xs text-slate-500 font-medium mt-1">Force local processing for sensitive data.</p>
                    </div>
                  </div>
                  <button 
                    onClick={() => setIsLocalOnly(!isLocalOnly)}
                    className={`w-14 h-8 rounded-full transition-all relative ${isLocalOnly ? 'bg-emerald-600' : 'bg-white/10'}`}
                  >
                    <div className={`absolute top-1 w-6 h-6 bg-white rounded-full transition-all ${isLocalOnly ? 'left-7' : 'left-1'}`}></div>
                  </button>
                </div>
              </div>
              
              <button 
                onClick={createBot}
                disabled={isCreating || !botName}
                className="w-full py-6 bg-blue-600 hover:bg-blue-500 text-white rounded-[1.5rem] text-sm font-black uppercase tracking-[0.4em] transition-all shadow-2xl shadow-blue-600/30 disabled:opacity-50 flex items-center justify-center gap-4"
              >
                {isCreating ? "Synthesizing Node..." : <><ShieldCheck size={20} /> Authorize Deployment</>}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
