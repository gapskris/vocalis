"use client";
import React, { useState, useRef, useEffect, useCallback } from "react";
import { useAuth } from "@/app/context/AuthContext";
import { 
  ArrowLeft, 
  X, 
  Mic, 
  Send, 
  Paperclip, 
  History, 
  Database, 
  Cpu, 
  Activity,
  ShieldCheck,
  Sparkles,
  Search,
  Phone,
  PhoneOff,
  Trash2
} from "lucide-react";
import { useVoice } from "@/hooks/useVoice";
import { useDataSources } from "@/hooks/useDataSources";
import { useConversations } from "@/hooks/useConversations";
import { useChat } from "@/hooks/useChat";
import { useToast } from "@/hooks/useToast";
import ReasoningTrace from "./ReasoningTrace";
import { InstitutionalSeal } from "./Branding";

interface ChatProps {
  onClose: () => void;
  botName?: string;
  botId: number;
  conversationId?: number | null;
}

export default function VocalisChatTerminal({ onClose, botName, botId, conversationId: initialConvId }: ChatProps) {
  const { user } = useAuth();
  const toast = useToast();
  const [input, setInput] = useState("");
  const [showPanel, setShowPanel] = useState<'history' | 'sources' | null>(null);
  const [isFullScreen, setIsFullScreen] = useState(false);
  const [showTrace, setShowTrace] = useState(true);
  
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Core Hooks
  const {
    conversationId,
    conversationIdRef,
    botConversations,
    messages,
    setMessages,
    selectConversation,
    saveMessage,
    deleteConversation,
    createNewConversation,
  } = useConversations({ botId, initialConversationId: initialConvId });

  const { dataSources, deleteDataSource } = useDataSources({ botId, showSources: showPanel === 'sources' });

  const speakTextRef = useRef<(text: string) => void>(() => {});
  const { loading, sendMessage: sendMessageHook } = useChat({
    botId,
    botName: botName || "Agent",
    conversationId,
    conversationIdRef,
    setMessages,
    createNewConversation,
    saveMessage,
    onSpeak: (text) => speakTextRef.current(text)
  });

  const { 
    isListening, 
    callState, 
    toggleCall, 
    toggleVoice, 
    speakText 
  } = useVoice({ 
    botId, 
    conversationId, 
    messages, 
    loading, 
    onTranscript: (t) => setInput(prev => prev + " " + t),
    onSpeechProcessed: (res) => {
        if (res.ai_text) {
          setMessages(prev => [...prev, { role: "bot", text: res.ai_text, created_at: new Date().toISOString() }]);
        }
    }
  });

  useEffect(() => { speakTextRef.current = speakText; }, [speakText]);
  useEffect(() => { messagesEndRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, loading]);

  const handleSend = () => {
    if (!input.trim()) return;
    sendMessageHook(input);
    setInput("");
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-8 bg-black/95 backdrop-blur-[120px] animate-in fade-in duration-1000">
      
      {/* Crystalline Terminal Frame */}
      <div className={`glass-obsidian w-full ${isFullScreen ? 'h-full' : 'max-w-7xl h-[94vh]'} rounded-[4rem] border-white/5 shadow-[0_0_80px_rgba(0,0,0,1)] flex overflow-hidden relative transition-all duration-1000`}>
        
        {/* Neural Wave Background */}
        <div className="absolute inset-0 neural-bg opacity-30 pointer-events-none"></div>
        <div className="absolute top-1/4 left-0 w-[800px] h-64 bg-blue-600/5 blur-[150px] -rotate-12 pointer-events-none"></div>

        {/* Header: Institutional Header matching Pic 2 */}
        <div className="absolute top-0 inset-x-0 h-32 px-14 flex items-center justify-between z-30 pointer-events-none">
          <div className="flex items-center gap-10 pointer-events-auto">
             <button onClick={onClose} className="w-14 h-14 rounded-3xl bg-white/5 border border-white/5 flex items-center justify-center text-slate-400 hover:text-white transition-all shadow-xl active:scale-95">
                <ArrowLeft size={24} />
             </button>
             <div className="flex items-center gap-4">
                <div className="w-12 h-12 rounded-2xl bg-blue-600/10 border border-blue-500/20 flex items-center justify-center text-blue-400 text-sm font-black shadow-lg shadow-blue-600/10 animate-pulse">V</div>
                <h2 className="text-2xl font-black text-white tracking-widest uppercase italic">{botName || "Vocalis AI"}</h2>
             </div>
          </div>
          <div className="flex items-center gap-10 pointer-events-auto">
             <div className="flex items-center gap-6">
                <button onClick={() => setShowPanel(showPanel === 'history' ? null : 'history')} className={`p-2 transition-all ${showPanel === 'history' ? 'text-blue-400' : 'text-slate-600 hover:text-slate-400'}`}><History size={20} /></button>
                <button onClick={() => setShowPanel(showPanel === 'sources' ? null : 'sources')} className={`p-2 transition-all ${showPanel === 'sources' ? 'text-emerald-400' : 'text-slate-600 hover:text-slate-400'}`}><Database size={20} /></button>
                <button onClick={() => setShowTrace(!showTrace)} className={`p-2 transition-all ${showTrace ? 'text-purple-400' : 'text-slate-600 hover:text-slate-400'}`}><Activity size={20} /></button>
                <div className="w-px h-6 bg-white/10 mx-2"></div>
                <button className="text-[10px] font-black uppercase tracking-widest text-slate-400 hover:text-white transition-opacity">Settings</button>
             </div>
             <button onClick={toggleCall} className={`w-14 h-14 rounded-full flex items-center justify-center transition-all duration-500 ${callState === 'connected' ? 'bg-red-500 text-white animate-pulse' : 'bg-blue-600 text-white shadow-2xl shadow-blue-600/40 hover:scale-105'}`}>
                {callState === 'connected' ? <PhoneOff size={22} /> : <Phone size={22} />}
             </button>
          </div>
        </div>

        {/* Inventory Slide-out Panel */}
        <div className={`w-96 border-r border-white/5 flex flex-col transition-all duration-700 bg-black/40 backdrop-blur-3xl z-40 ${showPanel ? 'translate-x-0' : '-translate-x-full absolute h-full opacity-0 pointer-events-none'}`}>
          <div className="p-12 border-b border-white/5 flex items-center justify-between">
            <h3 className="text-[11px] font-black uppercase tracking-[0.5em] text-white decoration-blue-500 underline underline-offset-8">
               {showPanel === 'history' ? 'Sequences' : 'Inventory'}
            </h3>
            <button onClick={() => setShowPanel(null)} className="text-slate-500 hover:text-white"><X size={20} /></button>
          </div>
          <div className="flex-1 overflow-y-auto p-8 custom-scrollbar">
            {showPanel === 'history' ? (
              <div className="space-y-4">
                {botConversations.map(conv => (
                  <button key={conv.id} onClick={() => selectConversation(conv.id)} className={`w-full text-left p-6 rounded-[2rem] border transition-all ${conversationId === conv.id ? 'bg-blue-600/10 border-blue-500/20 text-white' : 'border-transparent text-slate-500 hover:bg-white/5'}`}>
                    <p className="text-xs font-black truncate uppercase tracking-tight mb-2">{conv.title || `Session ${conv.id}`}</p>
                    <p className="text-[9px] font-black opacity-40 uppercase">{new Date(conv.updated_at).toLocaleDateString()}</p>
                  </button>
                ))}
              </div>
            ) : (
              <div className="space-y-4">
                {dataSources.map(source => (
                  <div key={source.id} className="p-5 rounded-[1.5rem] bg-white/[0.03] border border-white/5 flex items-center justify-between group">
                    <div className="flex items-center gap-4">
                      <Database size={16} className="text-emerald-400" />
                      <span className="text-[10px] font-black text-slate-400 truncate w-32 uppercase">{source.filename}</span>
                    </div>
                    <button onClick={() => deleteDataSource(source.id)} className="opacity-0 group-hover:opacity-100 text-red-500 hover:bg-red-500/10 p-2 rounded-xl transition-all"><Trash2 size={16} /></button>
                  </div>
                ))}
            </div>
            )}
          </div>
        </div>

        {/* Central Neural Interface (Pic 2) */}
        <div className="flex-1 flex flex-col relative z-20 min-w-0">
          <div className="flex-1 overflow-y-auto p-20 pt-44 space-y-20 no-scrollbar">
            {messages.map((m, i) => (
              <div key={i} className={`flex gap-10 ${m.role === 'user' ? 'flex-row-reverse' : 'flex-row'} items-start group animate-in fade-in slide-in-from-bottom-8 duration-1000`}>
                <div className={`w-16 h-16 rounded-[2rem] flex items-center justify-center shrink-0 border-2 transition-all duration-500 ${m.role === 'user' ? 'bg-blue-600 border-blue-400 shadow-2xl' : 'glass-obsidian border-blue-500/30'}`}>
                   {m.role === 'bot' ? <div className="w-8 h-8 rounded-full bg-blue-500 flex items-center justify-center text-white font-black text-[10px]">V</div> : (user?.name?.charAt(0) || 'U')}
                </div>
                <div className={`max-w-[70%] space-y-4`}>
                  <div className={`relative p-12 rounded-[3.5rem] text-[18px] font-bold leading-relaxed shadow-[0_20px_50px_rgba(0,0,0,0.5)] transition-all duration-700 hover:scale-[1.01] ${m.role === 'user' ? 'bg-blue-900/20 text-white border border-blue-500/30 rounded-tr-none' : 'glass-obsidian text-slate-100 border border-white/10 rounded-tl-none'}`}>
                    <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-white/10 to-transparent"></div>
                    <p className="relative z-10">{m.text}</p>
                    <div className="flex items-center gap-4 mt-8 opacity-20 text-[10px] font-black uppercase tracking-[0.4em]">
                       <span>{m.role === 'user' ? 'ID Authorized' : 'Neural Trace v4'}</span>
                       <div className="w-1.5 h-1.5 rounded-full bg-current"></div>
                       <span>{new Date(m.created_at).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</span>
                    </div>
                  </div>
                </div>
              </div>
            ))}
            {loading && (
              <div className="p-12 glass-obsidian border-white/5 rounded-[3.5rem] w-fit flex items-center gap-4 animate-pulse">
                 <div className="flex gap-2">
                    <div className="w-2.5 h-2.5 bg-blue-500 rounded-full animate-bounce [animation-delay:-0.3s]"></div>
                    <div className="w-2.5 h-2.5 bg-blue-500 rounded-full animate-bounce [animation-delay:-0.15s]"></div>
                    <div className="w-2.5 h-2.5 bg-blue-500 rounded-full animate-bounce"></div>
                 </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="p-20 pt-0 mt-auto relative bg-gradient-to-t from-black via-black/80 to-transparent">
             <div className="max-w-4xl mx-auto relative group">
                {isListening && <div className="absolute inset-[-4px] bg-red-600/20 blur-[40px] animate-pulse rounded-[4rem] pointer-events-none"></div>}
                <div className="relative flex items-center gap-8 p-5 rounded-[4rem] glass-obsidian border border-white/10 shadow-[0_40px_120px_rgba(0,0,0,0.8)] transition-all duration-500 group-hover:border-white/20">
                   <button onClick={toggleVoice} className={`w-20 h-20 rounded-[2.5rem] flex items-center justify-center transition-all duration-500 ${isListening ? 'bg-red-600 text-white shadow-2xl scale-105 rotate-12' : 'bg-white/5 text-slate-500 hover:text-white'}`}><Mic size={32} /></button>
                   <input type="text" value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && handleSend()} placeholder="Synthesize command..." className="flex-1 bg-transparent text-2xl font-black text-white placeholder:text-slate-800 focus:outline-none min-w-0 tracking-tight" />
                   <button onClick={handleSend} className="w-20 h-20 rounded-[2.5rem] bg-blue-600 text-white flex items-center justify-center shadow-2xl hover:bg-blue-500 hover:scale-105 active:scale-95 transition-all"><Send size={32} /></button>
                </div>
             </div>
          </div>
        </div>

        {/* Reasoning Matrix (Pic 2 standard) */}
        <div className={`transition-all duration-1000 border-l border-white/5 ${showTrace ? 'w-[480px] opacity-100' : 'w-0 opacity-0 pointer-events-none'}`}>
           <ReasoningTrace />
        </div>

      </div>
    </div>
  );
}
