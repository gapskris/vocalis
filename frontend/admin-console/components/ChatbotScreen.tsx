"use client";
/* eslint-disable react/no-danger-with-children */
import React, { useState, useRef, useEffect, useCallback } from "react";
import { useAuth } from "@/app/context/AuthContext";
import { fetchWithAuth } from "@/lib/api";
import { ArrowLeft, Globe, Maximize2, Minimize2, Phone, PhoneOff, Mic, Trash2, Edit2, Check, X } from "lucide-react";
import KnowledgeConnectors from "./KnowledgeConnectors";
import { useVoice } from "@/hooks/useVoice";
import { useDataSources } from "@/hooks/useDataSources";
import { useConversations, Message, BotConversation } from "@/hooks/useConversations";
import { useChat } from "@/hooks/useChat";
import { useToast } from "@/hooks/useToast";
import { useDesignSystem } from "@/app/context/DesignSystemContext";
import ConfirmModal from "./ConfirmModal";

interface ChatbotScreenProps {
  onClose: () => void;
  botName?: string;
  botId: number;
  conversationId?: number | null;
  isNewChat?: boolean;
}

export default function ChatbotScreen({ onClose, botName, botId, conversationId: initialConversationId, isNewChat }: ChatbotScreenProps) {
  const { user } = useAuth();
  const { designMode } = useDesignSystem();

  // Local UI States
  const [input, setInput] = useState("");
  const [uploadStatus, setUploadStatus] = useState<'success' | 'error' | null>(null);
  const [showHistory, setShowHistory] = useState(false);
  const [showConversationsList, setShowConversationsList] = useState(false);
  const [showSources, setShowSources] = useState(false);
  const [showSyncModal, setShowSyncModal] = useState(false);
  const [showFeedbackSuccess, setShowFeedbackSuccess] = useState(false);
  const [isFullScreen, setIsFullScreen] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [url, setUrl] = useState("");
  const toast = useToast();
  
  // Refs
  const fileInputRef = useRef<HTMLInputElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  
  const [botConfig, setBotConfig] = useState<any>(null);
  const [editingConvId, setEditingConvId] = useState<number | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [deleteConvId, setDeleteConvId] = useState<number | null>(null);

  const confirmDeleteConversation = () => {
    if (deleteConvId) {
      deleteConversation(deleteConvId);
      setDeleteConvId(null);
    }
  };

  // 1. Hook - Conversations & Messages
  const {
    conversationId,
    conversationIdRef,
    botConversations,
    setConversationId,
    messages,
    userRating,
    setUserRating,
    userComment,
    setUserComment,
    feedbackSubmitted,
    setFeedbackSubmitted,
    queryHistory,
    setQueryHistory,
    setMessages,
    selectConversation,
    createNewConversation,
    loadConversation,
    submitFeedback,
    saveMessage,
    deleteConversation,
    renameConversation
  } = useConversations({ botId, initialConversationId, isNewChat });

  // 2. Hook - Data Sources
  const dataSourcesHook = useDataSources({ botId, showSources });
  const { dataSources, uploadProgress, fetchDataSources, deleteDataSource } = dataSourcesHook;

  // Refs for circular dependencies
  const speakTextRef = useRef<(text: string, force?: boolean) => void>(() => {});

  // Stabilize onSpeak with useCallback — the ref means we never need to update deps
  const onSpeakStable = useCallback((text: string) => speakTextRef.current(text), []);

  const handleTranscript = useCallback((transcript: string) => {
    if (transcript === "") {
      setInput("");
      return;
    }
    setInput(prev => prev ? (prev.endsWith(' ') ? prev + transcript : prev + ' ' + transcript) : transcript);
  }, []);

  // 3. Hook - Chat & Streaming
  const {
    loading,
    isShadowMode,
    setIsShadowMode,
    sendMessage: sendMessageHook,
    setLoading
  } = useChat({
    botId,
    botName: botName || "Assistant",
    conversationId,
    conversationIdRef,
    setMessages,
    createNewConversation,
    saveMessage,
    onSpeak: onSpeakStable
  });

  const handleSpeechProcessed = useCallback((result: any) => {
    if (result.conversation_id && result.conversation_id !== conversationId) {
      setConversationId(result.conversation_id);
    }
    
    // Construct new messages to append to state
    const newMessages: Message[] = [];
    if (result.user_text) {
      newMessages.push({ 
        role: "user", 
        text: result.user_text, 
        created_at: new Date().toISOString() 
      });
    }
    if (result.ai_text) {
      newMessages.push({ 
        role: "bot", 
        text: result.ai_text, 
        source: result.source,
        created_at: new Date().toISOString() 
      });
    }
    
    if (newMessages.length > 0) {
      setMessages(prev => [...prev, ...newMessages]);
      // Only clear input if we actually got a user_text (initial transcription)
      if (result.user_text) setInput("");
    }
  }, [conversationId, setConversationId, setMessages, setInput]);

  const formatTime = (dateStr: string) => {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffDays = Math.floor(diffMs / 86400000);
    if (diffDays < 7) return `${diffDays}d ago`;
    return date.toLocaleDateString();
  };

  // Helper to render text with bolding
  const renderProcessedText = (text: string) => {
    if (!text) return null;
    const parts = text.split(/(\*\*.*?\*\*)/g);
    return parts.map((part, index) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return <strong key={index} className="font-bold text-blue-600/90">{part.slice(2, -2)}</strong>;
      }
      return part;
    });
  };

  // 4. Hook - Voice
  const { 
    isListening, 
    isSpeaking, 
    isProcessing,
    callState, 
    voiceEnabled, 
    isMediaRecorderAvailable,
    toggleCall, 
    toggleVoice, 
    startListening, 
    stopListening, 
    speakText,
    isRecognitionAvailable
  } = useVoice({ 
    botId, 
    conversationId,          // ← keep voice utterances in the same conversation
    botConfig, 
    messages, 
    loading, 
    onTranscript: handleTranscript,
    onSpeechProcessed: handleSpeechProcessed
  });

  // Connect speakText to ref
  useEffect(() => {
    speakTextRef.current = speakText;
  }, [speakText]);

  // Handle scrolling
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading, showConversationsList]);

  // Fetch Bot Config
  useEffect(() => {
    async function fetchBotConfig() {
      try {
        const response = await fetchWithAuth(`/api/proxy/api/bots/${botId}`);
        if (response.ok) {
          setBotConfig(await response.json());
        }
      } catch (error) {
        console.error('Error fetching bot config:', error);
      }
    }
    fetchBotConfig();
  }, [botId]);

  // Pillar 4: Shadow Mode Initial State + Resumption Polling
  const shadowModeRef = useRef(isShadowMode);
  useEffect(() => {
    shadowModeRef.current = isShadowMode;
  }, [isShadowMode]);

  useEffect(() => {
    if (conversationId) {
      const checkStatus = async () => {
        try {
          const resp = await fetch(`/api/approvals/pending?conversation_id=${conversationId}`);
          if (resp.ok) {
            const pendingArr = await resp.json();
            const isNowPending = pendingArr.length > 0;
            
            // Detection of resolution: was pending, now is NOT pending
            if (shadowModeRef.current && !isNowPending) {
              toast.success("Administrator has authorized the action. Resuming...");
              sendMessageHook("[SYSTEM_RESUME]: Action resolved by administrator. Please continue.");
            }
            
            setIsShadowMode(isNowPending);
          }
        } catch {}
      };
      
      checkStatus();
      
      const interval = setInterval(checkStatus, 5000);
      return () => clearInterval(interval);
    }
  }, [conversationId, setIsShadowMode, sendMessageHook]);

  // Simplified Upload logic using useDataSources
  async function uploadDocument() {
    if (!file && !url) return false;
    
    setLoading(true);
    try {
      if (url) {
        const urlPattern = /^(https?:\/\/)/i;
        if (!urlPattern.test(url)) {
          toast.error("Invalid URL. Must start with http:// or https://");
          return false;
        }
      }
      const result = await dataSourcesHook.uploadDocument(file, url);
      
      if (result.success) {
        toast.success(result.message);
        setUploadStatus('success');
        setFile(null);
        setUrl("");
        if (fileInputRef.current) fileInputRef.current.value = "";
        setTimeout(() => setUploadStatus(null), 3000);
        return true;
      } else {
        toast.error(result.message);
        setUploadStatus('error');
        setTimeout(() => setUploadStatus(null), 3000);
        return false;
      }
    } finally {
      setLoading(false);
    }
  }

  const handleSendMessage = async (overrideText?: string) => {
    const textToUse = overrideText || input;
    if (!textToUse.trim() && !file && !url) return;

    if (file || url) {
      const success = await uploadDocument();
      if (!success) return;
    }

    if (textToUse.trim()) {
      await sendMessageHook(textToUse);
      setInput("");
    }
  };

  function clearChat() {
    setMessages([]);
    setFile(null);
    setUrl("");
    setQueryHistory([]);
    // Conversation ID is managed by the hook, but we can reset the screen
    setConversationId(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  return (
    <div style={{
      background: designMode === 'modern' ? "linear-gradient(135deg, #ffffff 0%, #f8fafc 100%)" : "#0f172a",
      borderRadius: isFullScreen ? 0 : 16,
      padding: 0,
      maxWidth: isFullScreen ? "100%" : 750,
      minWidth: isFullScreen ? "100%" : 550,
      margin: isFullScreen ? 0 : "40px auto",
      boxShadow: isFullScreen ? "none" : (designMode === 'modern' ? "0 10px 40px rgba(0, 0, 0, 0.1)" : "0 20px 50px rgba(0, 0, 0, 0.4)"),
      overflow: "hidden",
      border: isFullScreen ? "none" : (designMode === 'modern' ? "1px solid #e2e8f0" : "1px solid rgba(255,255,255,0.1)"),
      display: "flex",
      flexDirection: "column",
      height: isFullScreen ? "100vh" : "85vh",
      maxHeight: isFullScreen ? "100%" : "850px",
      position: isFullScreen ? "fixed" : "relative",
      top: isFullScreen ? 0 : "auto",
      left: isFullScreen ? 0 : "auto",
      zIndex: isFullScreen ? 9999 : 1
    }}>
      {/* Header */}
      <div className={`px-6 py-5 flex items-center justify-between border-b transition-colors ${designMode === 'modern' ? 'bg-white border-slate-200 text-slate-900' : 'bg-gradient-to-br from-slate-900 to-slate-800 border-white/10 text-white'}`}>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <button
            onClick={onClose}
            className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-bold rounded-lg transition-all mr-2 border ${designMode === 'modern' ? 'text-slate-500 hover:text-slate-900 hover:bg-slate-100 border-slate-200' : 'text-slate-400 hover:text-white hover:bg-white/10 border-white/5'}`}
            title="Back to Dashboard"
          >
            <ArrowLeft size={14} />
            <span>Back</span>
          </button>
          <div className={`w-11 h-11 rounded-xl flex items-center justify-center overflow-hidden shrink-0 ${designMode === 'modern' ? 'bg-slate-100 border border-slate-200' : 'bg-slate-800 shadow-blue-500/10 border border-white/5'}`}>
            <img src="/bot-icon-clean.png" alt="TruBot" className="w-8 h-8 object-contain" />
          </div>
          <div>
            <div style={{ fontWeight: 700, fontSize: 16 }}>{botName}</div>
            <div style={{ fontSize: 12, opacity: 0.7 }}>Always here to help</div>
          </div>
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          {/* Voice Toggle button */}
          <button
            onClick={toggleVoice}
            className={`flex items-center justify-center px-2.5 py-1.5 rounded-lg border transition-all cursor-pointer ${
              voiceEnabled 
                ? "bg-blue-500/10 border-blue-500/20 text-blue-500 hover:bg-blue-500/20" 
                : designMode === 'modern' 
                  ? "bg-slate-100 border-slate-200 text-slate-500 hover:bg-slate-200 hover:text-slate-700"
                  : "bg-white/5 border-white/10 text-white/50 hover:bg-white/10 hover:text-white/70"
            }`}
            title={voiceEnabled ? "Turn off auto-read" : "Turn on auto-read"}
          >
            {voiceEnabled ? (
              <div className="flex items-center gap-1.5">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                  <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
                  <path d="M15.54 8.46a5 5 0 0 1 0 7.07"></path>
                  <path d="M19.07 4.93a10 10 0 0 1 0 14.14"></path>
                </svg>
                {isSpeaking && <span className="flex gap-0.5"><span className="w-1 h-2 bg-blue-500 animate-pulse"></span><span className="w-1 h-3 bg-blue-500 animate-pulse delay-75"></span></span>}
              </div>
            ) : (
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
                <line x1="23" y1="9" x2="17" y2="15"></line>
                <line x1="17" y1="9" x2="23" y2="15"></line>
              </svg>
            )}
          </button>

          {/* Voice Call Button — only shown when browser supports MediaRecorder */}
          {isMediaRecorderAvailable && (
          <button
            onClick={toggleCall}
            className={`flex items-center justify-center p-2 rounded-lg transition-all border shadow-lg ${
              callState === 'connected' 
                ? "bg-red-500 border-red-400 text-white animate-pulse shadow-red-500/30" 
                : callState === 'ringing'
                ? "bg-yellow-500 border-yellow-400 text-white animate-bounce shadow-yellow-500/30"
                : "bg-emerald-500 border-emerald-400 text-white hover:bg-emerald-400 hover:scale-105 shadow-emerald-500/30"
            }`}
            title={callState !== 'idle' ? "End Call" : "Start Voice Call"}
          >
            {callState !== 'idle' ? <PhoneOff size={16} /> : <Phone size={16} />}
          </button>
          )}

          {/* Scaling Toggle Button */}
          <button
            onClick={() => setIsFullScreen(!isFullScreen)}
            className={`flex items-center justify-center p-2 rounded-lg transition-all border ${designMode === 'modern' ? 'bg-blue-500/10 border-blue-500/20 text-blue-400 hover:bg-blue-500/20' : 'bg-white/5 border-white/10 text-white/70 hover:text-white hover:bg-white/10'}`}
            title={isFullScreen ? "Small Screen" : "Full Screen"}
          >
            {isFullScreen ? <Minimize2 size={16} /> : <Maximize2 size={16} />}
          </button>
          
          <div className="flex items-center gap-2 relative">


            <div className="relative">
              <button
                onClick={() => setShowConversationsList(!showConversationsList)}
                className="flex items-center gap-2 bg-blue-500/10 text-blue-400 border border-blue-500/20 rounded-lg px-3 py-1.5 text-xs font-semibold hover:bg-blue-500/20 transition-all"
                title="Switch conversations"
              >
                💬 History ({botConversations.length})
                <span className="text-[10px] opacity-70">▼</span>
              </button>
          
          {/* Dropdown Menu */}
          {showConversationsList && (
             <>
              <div className="fixed inset-0 z-10 cursor-default" onClick={() => setShowConversationsList(false)} />
              <div className={`absolute right-0 top-full mt-2 w-72 backdrop-blur-xl border rounded-xl shadow-2xl z-20 overflow-hidden flex flex-col animate-in fade-in zoom-in-95 duration-200 ${designMode === 'modern' ? 'bg-white/95 border-slate-200' : 'bg-slate-900/95 border-white/10'}`}>
                <div className={`p-3 border-b flex justify-between items-center ${designMode === 'modern' ? 'border-slate-100 bg-slate-50/50' : 'border-white/10 bg-white/5'}`}>
                   <span className={`text-xs font-bold uppercase tracking-wider ${designMode === 'modern' ? 'text-slate-500' : 'text-slate-400'}`}>Recent Chats</span>
                   <button
                     onClick={() => {
                        setConversationId(null);
                        setMessages([]);
                        setQueryHistory([]);
                        setShowConversationsList(false);
                     }}
                     className="text-xs text-blue-500 font-semibold hover:underline"
                   >
                     + New Chat
                   </button>
                </div>
                <div className="max-h-64 overflow-y-auto">
                   {botConversations.length === 0 ? (
                      <div className="p-8 text-center text-slate-400 text-xs">No history yet.</div>
                   ) : (
                      botConversations.map((conv) => (
                        <div
                          key={conv.id}
                          className={`p-3 text-left border-l-4 transition-colors relative group 
                            ${conversationId === conv.id 
                              ? 'border-blue-500 bg-blue-50/50' 
                              : designMode === 'modern' 
                                ? 'border-transparent hover:bg-slate-50' 
                                : 'border-transparent hover:bg-white/5'}`}
                        >
                          {editingConvId === conv.id ? (
                            <div 
                              className={`flex gap-2 items-center flex-1 z-50 rounded p-1 ${designMode === 'modern' ? 'bg-white' : 'bg-slate-800'}`}
                              style={{ isolation: 'isolate', pointerEvents: 'auto' }}
                              onClick={(e) => { e.preventDefault(); e.stopPropagation(); }}
                            >
                              <input 
                                type="text"
                                value={editTitle}
                                onChange={(e) => setEditTitle(e.target.value)}
                                onClick={(e) => { e.preventDefault(); e.stopPropagation(); }}
                                onKeyDown={async (e) => {
                                  if (e.key === 'Enter' && editTitle.trim()) {
                                    e.preventDefault(); e.stopPropagation();
                                    await renameConversation(conv.id, editTitle.trim());
                                    setEditingConvId(null);
                                  } else if (e.key === 'Escape') {
                                    e.preventDefault(); e.stopPropagation();
                                    setEditingConvId(null);
                                  }
                                }}
                                autoFocus
                                className={`flex-1 px-2 py-1 text-sm outline-none border-2 border-blue-500 rounded font-bold ${designMode === 'modern' ? 'text-black bg-white' : 'text-white bg-slate-900'}`}
                                placeholder="Edit title..."
                              />
                              <button 
                                onClick={async (e) => { 
                                  e.preventDefault(); 
                                  e.stopPropagation(); 
                                  if (editTitle.trim()) { 
                                    await renameConversation(conv.id, editTitle.trim()); 
                                    setEditingConvId(null); 
                                  } 
                                }} 
                                className="p-1 text-white bg-green-500 hover:bg-green-600 rounded flex items-center justify-center shadow-sm"
                                style={{ height: '28px', width: '28px' }}
                              >
                                <Check size={16} strokeWidth={3} />
                              </button>
                              <button 
                                onClick={(e) => { 
                                  e.preventDefault(); 
                                  e.stopPropagation(); 
                                  setEditingConvId(null); 
                                }} 
                                className="p-1 text-white bg-slate-400 hover:bg-slate-500 rounded flex items-center justify-center shadow-sm"
                                style={{ height: '28px', width: '28px' }}
                              >
                                <X size={16} strokeWidth={3} />
                              </button>
                            </div>
                          ) : (
                            <>
                              <div onClick={() => selectConversation(conv.id)} className="flex-1 cursor-pointer pr-12">
                                <div className={`text-sm font-medium truncate ${conversationId === conv.id ? 'text-blue-600' : (designMode === 'modern' ? 'text-slate-700' : 'text-slate-200')}`}>
                                   {conv.title || `Conversation ${conv.id}`}
                                </div>
                                <div className={`text-[10px] mt-1 ${designMode === 'modern' ? 'text-slate-400' : 'text-slate-500'}`}>
                                   {formatTime(conv.updated_at)} • {new Date(conv.updated_at).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}
                                </div>
                              </div>
                              
                              <div className="absolute right-2 top-1/2 -translate-y-1/2 opacity-0 group-hover:opacity-100 flex items-center gap-1 transition-all">
                                <button
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    setEditingConvId(conv.id);
                                    setEditTitle(conv.title || `Conversation ${conv.id}`);
                                  }}
                                  className="p-1.5 text-slate-400 hover:text-blue-500 hover:bg-blue-50 rounded-lg"
                                  title="Rename conversation"
                                >
                                  <Edit2 size={14} />
                                </button>
                                <button
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    setDeleteConvId(conv.id);
                                  }}
                                  className="p-1.5 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-lg"
                                  title="Delete conversation"
                                >
                                  <Trash2 size={14} />
                                </button>
                              </div>
                            </>
                          )}
                        </div>
                      ))
                   )}
                </div>
              </div>
             </>
          )}
          </div>
        </div>
      </div>
    </div>

      {/* Messages Area */}
      <div style={{
        flex: 1,
        overflowY: "auto",
        padding: "24px 24px",
        background: designMode === 'modern' ? "linear-gradient(180deg, #ffffff 0%, #f8fafc 100%)" : "transparent",
        display: "flex",
        flexDirection: "column",
        gap: 12
      }}>
        {messages.length === 0 && (
          <div style={{
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            height: "100%",
            textAlign: "center",
            color: designMode === 'modern' ? "#64748b" : "#94a3b8"
          }}>
            <div style={{ fontSize: 48, marginBottom: 16 }}>💬</div>
            <div style={{ fontSize: 18, fontWeight: 600, marginBottom: 8, color: designMode === 'modern' ? "#1e293b" : "#f1f5f9" }}>Start a conversation</div>
            <div style={{ fontSize: 14, color: designMode === 'modern' ? "#94a3b8" : "#64748b" }}>Ask me anything or upload documents to get started</div>
          </div>
        )}
        {messages.map((m, i) => {
          const prefix = m.role === "user" ? `${user?.name || 'You'}` : `${botName}`;
          const isLastBotMessage = m.role === "bot" && i === messages.length - 1;
          const isTyping = isLastBotMessage && !m.text && loading; // Simple typing check

          return (
            <div key={i} className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              {m.role === "bot" && (
                <div className="w-8 h-8 rounded-xl bg-blue-600 flex items-center justify-center shadow-md shadow-blue-500/30 border border-blue-400/20 shrink-0 overflow-hidden">
                  <img src="/bot-icon-clean.png" alt="Bot" className="w-6 h-6 object-contain" />
                </div>
              )}
              
              <div className={`flex flex-col gap-1 max-w-[70%] group ${m.role === 'user' ? 'items-end' : 'items-start'}`}>
                 <div className="flex items-center gap-2">
                   <span className={`text-xs font-semibold ${m.role === 'user' ? 'text-blue-500' : 'text-blue-600'}`}>
                      {prefix} {isLastBotMessage && isSpeaking && "🔊"}
                   </span>
                   {m.role === 'bot' && (
                     <button 
                       onClick={() => speakText(m.text, true)}
                       className="opacity-0 group-hover:opacity-100 transition-opacity p-1 hover:bg-slate-200 rounded text-[10px]"
                       title="Read aloud"
                     >
                        🔊
                     </button>
                   )}
                   {/* Timestamp on hover */}
                   {m.created_at && (
                     <span className="text-[10px] text-slate-400 opacity-0 group-hover:opacity-100 transition-opacity">
                       {formatTime(m.created_at)} ({new Date(m.created_at).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})})
                     </span>
                   )}
                 </div>

                 <div className={`
                    p-3 rounded-2xl text-sm leading-relaxed shadow-sm
                    ${m.role === 'user' 
                      ? 'bg-gradient-to-br from-blue-500 to-blue-600 text-white rounded-tr-sm shadow-blue-500/20' 
                      : designMode === 'modern' 
                        ? 'bg-slate-100/80 text-slate-800 rounded-tl-sm border border-slate-200/50' 
                        : 'bg-slate-800/80 text-slate-100 rounded-tl-sm border border-white/5'}
                 `}>
                    {isTyping ? (
                      <div className="flex space-x-1 h-5 items-center px-1">
                        <div className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:-0.3s]"></div>
                        <div className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:-0.15s]"></div>
                        <div className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce"></div>
                      </div>
                    ) : (
                      <div className="whitespace-pre-wrap break-words">
                        {renderProcessedText(m.text)}
                        {m.role === 'bot' && m.source && (
                          <div className={`mt-2 text-[9px] px-1.5 py-0.5 rounded w-fit font-bold uppercase tracking-tight shadow-sm border ${
                            m.source.includes('Knowledge Base') && !m.source.includes('Hybrid')
                              ? 'bg-emerald-50 text-emerald-700 border-emerald-200' 
                              : 'bg-orange-50 text-orange-700 border-orange-200'
                          }`}>
                            Source: {m.source}
                          </div>
                        )}
                      </div>
                    )}
                 </div>
              </div>
            </div>
          );
        })}
        {callState === 'connected' && !isProcessing && (
          <div className="flex flex-col items-center justify-center py-8 animate-in fade-in slide-in-from-top duration-500">
            <div className="relative mb-4">
              <div className="absolute inset-0 bg-red-500 rounded-full animate-ping opacity-25"></div>
              <div className="relative w-16 h-16 rounded-full bg-red-500 flex items-center justify-center shadow-lg shadow-red-500/20">
                <Mic className="text-white" size={32} />
              </div>
            </div>
            <div className="text-sm font-bold text-red-500 uppercase tracking-widest animate-pulse">
              Listening — Speak now
            </div>
            <div className="text-xs text-slate-400 mt-2 italic">Auto-submits after you stop speaking</div>
          </div>
        )}

        {callState === 'ringing' && (
          <div className="flex flex-col items-center justify-center py-8 animate-in fade-in zoom-in duration-300">
            <div className="w-16 h-16 rounded-full bg-yellow-500/10 flex items-center justify-center border-2 border-yellow-500/20 animate-pulse mb-4">
              <Phone className="text-yellow-500" size={32} />
            </div>
            <div className="text-sm font-bold text-slate-500 uppercase tracking-widest animate-pulse">
              Routing Call...
            </div>
            <div className="text-xs text-slate-400 mt-2">Connecting to AI Voice Proxy</div>
          </div>
        )}

        {isProcessing && (
          <div className="flex flex-col items-center justify-center py-8 animate-in fade-in slide-in-from-bottom duration-500">
            <div className="flex space-x-2 mb-4">
              <div className="w-3 h-3 bg-blue-500 rounded-full animate-bounce [animation-delay:-0.3s]"></div>
              <div className="w-3 h-3 bg-blue-500 rounded-full animate-bounce [animation-delay:-0.15s]"></div>
              <div className="w-3 h-3 bg-blue-500 rounded-full animate-bounce"></div>
            </div>
            <div className="text-sm font-bold text-blue-500/60 uppercase tracking-widest">
              Processing Command...
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* User Feedback System */}
      {conversationId && messages.length > 0 && (!feedbackSubmitted || showFeedbackSuccess) && (
        <div style={{
          padding: "16px 24px",
          borderTop: designMode === 'modern' ? "1px solid #e2e8f0" : "1px solid rgba(255,255,255,0.1)",
          background: feedbackSubmitted ? "rgba(16, 185, 129, 0.05)" : (designMode === 'modern' ? "#f8fafc" : "#0f172a"),
          display: "flex",
          flexDirection: "column",
          gap: 12,
          position: "relative",
          zIndex: 2
        }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <span style={{ fontSize: 13, fontWeight: 600, color: designMode === 'modern' ? "#64748b" : "#94a3b8" }}>
              {feedbackSubmitted ? "✓ Thank you for your feedback!" : "How was this conversation?"}
            </span>
            {!feedbackSubmitted && userRating && (
              <button 
                onClick={async () => {
                  const success = await submitFeedback(userRating!, userComment);
                  if (!success) {
                    toast.error('Failed to submit feedback. Please try again.');
                  }
                }}
                style={{
                  background: "#3b82f6",
                  color: "#fff",
                  border: "none",
                  padding: "4px 12px",
                  borderRadius: 6,
                  fontSize: 12,
                  fontWeight: 600,
                  cursor: "pointer",
                  position: "relative",
                  zIndex: 3
                }}
              >
                Submit
              </button>
            )}
          </div>
          
          <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
            {[1, 2, 3, 4, 5].map((star) => (
              <button
                key={star}
                onClick={() => !feedbackSubmitted && setUserRating(star)}
                onMouseEnter={(e) => !feedbackSubmitted && (e.currentTarget.style.transform = "scale(1.2)")}
                onMouseLeave={(e) => !feedbackSubmitted && (e.currentTarget.style.transform = "scale(1)")}
                style={{
                  background: "none",
                  border: "none",
                  cursor: feedbackSubmitted ? "default" : "pointer",
                  fontSize: 24,
                  color: star <= (userRating || 0) ? "#f59e0b" : "#cbd5e0",
                  transition: "all 0.2s ease",
                  padding: 0
                }}
              >
                ★
              </button>
            ))}
          </div>

          {!feedbackSubmitted && userRating && (
            <textarea
              value={userComment}
              onChange={(e) => setUserComment(e.target.value)}
              placeholder="Any additional comments? (optional)"
              style={{
                width: "100%",
                padding: "8px 12px",
                borderRadius: 8,
                border: designMode === 'modern' ? "1px solid #e2e8f0" : "1px solid rgba(255,255,255,0.1)",
                background: designMode === 'modern' ? "white" : "#0f172a",
                color: designMode === 'modern' ? "inherit" : "white",
                fontSize: 13,
                fontFamily: "inherit",
                resize: "none",
                outline: "none"
              }}
              rows={2}
            />
          )}

          {feedbackSubmitted && userComment && (
            <p style={{ fontSize: 13, color: designMode === 'modern' ? "#64748b" : "#94a3b8", margin: 0, fontStyle: "italic" }}>
              &quot;{userComment}&quot;
            </p>
          )}
        </div>
      )}

      {/* Knowledge Base Toggle & Area */}
      <div style={{
        borderTop: designMode === 'modern' ? "1px solid #e2e8f0" : "1px solid rgba(255,255,255,0.1)",
        padding: "8px 24px",
        background: designMode === 'modern' ? "#f8fafc" : "#0f172a",
        display: "flex",
        flexDirection: "column",
        gap: 8
      }}>
        <button
          onClick={() => setShowSources(!showSources)}
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            width: "100%",
            background: "transparent",
            border: "none",
            cursor: "pointer",
            padding: "4px 0",
            color: "#64748b",
            transition: "all 0.2s ease"
          }}
          onMouseEnter={(e) => e.currentTarget.style.color = "#3b82f6"}
          onMouseLeave={(e) => e.currentTarget.style.color = designMode === 'modern' ? "#64748b" : "#94a3b8"}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13, fontWeight: 600 }}>
            <span>📁 Knowledge Base</span>
            <span style={{
              background: dataSources.length > 0 ? "#3b82f6" : "#cbd5e0",
              color: "#fff",
              padding: "1px 6px",
              borderRadius: 10,
              fontSize: 10
            }}>{dataSources.length}</span>
          </div>
          <span style={{ fontSize: 10, transition: "transform 0.3s ease", transform: showSources ? "rotate(180deg)" : "rotate(0deg)" }}>▼</span>
        </button>

        {showSources && (
          <div style={{
            display: "flex",
            flexDirection: "column",
            gap: 12,
            padding: "8px 0 12px 0",
            animation: "fadeIn 0.2s ease"
          }}>
            {/* Auto-Sync Button */}
            <button
              onClick={() => setShowSyncModal(true)}
              style={{
                display: "flex", alignItems: "center", gap: 6,
                background: "rgba(59, 130, 246, 0.1)",
                border: "1px solid rgba(59, 130, 246, 0.2)",
                color: "#3b82f6",
                padding: "8px 12px",
                borderRadius: 8,
                fontSize: 12, fontWeight: 600,
                cursor: "pointer", marginBottom: 8
              }}
            >
              <Globe size={14} />
              <span>Connect Website / Drive</span>
            </button>

            {/* Upload Area */}
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              <input
                type="text"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="Paste document URL..."
                style={{
                  width: "100%",
                  padding: "8px 12px",
                  borderRadius: 8,
                  border: designMode === 'modern' ? "1px solid #cbd5e0" : "1px solid rgba(255,255,255,0.1)",
                  background: designMode === 'modern' ? "white" : "#1e293b",
                  color: designMode === 'modern' ? "inherit" : "white",
                  fontSize: 13,
                  outline: "none"
                }}
                disabled={loading}
              />
              
              <label style={{
                display: "block",
                padding: "10px",
                border: uploadProgress !== null
                  ? "2px solid #3b82f6"
                  : designMode === 'modern' ? "2px dashed #cbd5e0" : "2px dashed rgba(255,255,255,0.1)",
                borderRadius: 8,
                textAlign: "center" as const,
                cursor: (loading || uploadProgress !== null) ? "not-allowed" : "pointer",
                fontSize: 13,
                color: uploadStatus === 'success' ? "#10b981" : (uploadProgress !== null ? "#3b82f6" : (designMode === 'modern' ? "#64748b" : "#94a3b8")),
                fontWeight: 600,
                background: uploadStatus === 'success' ? "rgba(16, 185, 129, 0.1)" : "transparent",
                position: "relative",
                overflow: "hidden"
              }}>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.txt,.docx"
                  style={{ display: "none" }}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) => setFile(e.target.files?.[0] || null)}
                  title="Upload document file"
                />
                {/* Animated progress fill */}
                {uploadProgress !== null && (
                  <span style={{
                    position: "absolute",
                    inset: 0,
                    background: "rgba(59,130,246,0.12)",
                    width: `${uploadProgress}%`,
                    transition: "width 0.3s ease",
                    borderRadius: 6
                  }} />
                )}
                <span style={{ position: "relative", zIndex: 1 }}>
                  {uploadProgress !== null
                    ? `⬆ Uploading… ${uploadProgress}%`
                    : uploadStatus === 'success'
                      ? "✓ Uploaded Successfully"
                      : (file ? `📄 ${file.name}` : "📎 Choose file or drag & drop")}
                </span>
              </label>
            </div>

            {/* Document List */}
            {dataSources.length > 0 && (
              <div style={{
                display: "flex",
                flexDirection: "column",
                gap: 6,
                maxHeight: "160px",
                overflowY: "auto",
                paddingRight: 4
              }}>
                {dataSources.map(ds => (
                  <div key={`${ds.type}-${ds.id}`} style={{
                    display: "flex", alignItems: "center", justifyContent: "space-between",
                    padding: "6px 10px", 
                    background: designMode === 'modern' ? "#fff" : "rgba(255,255,255,0.05)", 
                    borderRadius: 6,
                    border: designMode === 'modern' ? "1px solid #e2e8f0" : "1px solid rgba(255,255,255,0.1)", 
                    fontSize: 12,
                    color: designMode === 'modern' ? "inherit" : "#f1f5f9"
                  }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 6, overflow: "hidden" }}>
                      <span style={{ fontSize: 14 }}>{ds.type === 'connector' ? '🔄' : (ds.type === 'url' ? '🔗' : '📄')}</span>
                      <div style={{ display: "flex", flexDirection: "column", overflow: "hidden" }}>
                        <span style={{ fontWeight: 500, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", maxWidth: 180 }}>
                          {ds.name}
                        </span>
                        <span style={{ 
                          fontSize: 9, 
                          fontWeight: 700, 
                          textTransform: "uppercase",
                          color: (ds.status === 'completed' || ds.status === 'success') ? '#10b981' : (ds.status === 'failed' ? '#ef4444' : '#f59e0b')
                        }}>
                          {ds.status}
                        </span>
                      </div>
                    </div>
                    <button
                      onClick={() => deleteDataSource(ds.id, ds.name, ds.type)}
                      style={{ background: "none", border: "none", cursor: "pointer", color: "#ef4444", padding: 2 }}
                    >🗑️</button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Input Area */}
      <div style={{
        borderTop: designMode === 'modern' ? "1px solid #e2e8f0" : "1px solid rgba(255,255,255,0.1)",
        padding: "16px 24px",
        background: designMode === 'modern' ? "#fff" : "#1e293b",
        display: "flex",
        gap: 10,
        alignItems: "flex-start",
        position: "relative"
      }}>
        <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 8 }}>
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onFocus={(e: React.FocusEvent<HTMLInputElement>) => {
              setShowHistory(true);
              e.currentTarget.style.borderColor = "#3b82f6";
            }}
            onBlur={(e: React.FocusEvent<HTMLInputElement>) => {
              setTimeout(() => setShowHistory(false), 200);
              e.currentTarget.style.borderColor = "#e2e8f0";
            }}
            placeholder="Type your message..."
            style={{
              flex: 1,
              padding: "12px 16px",
              borderRadius: 8,
              border: designMode === 'modern' ? "1px solid #e2e8f0" : "1px solid rgba(255,255,255,0.1)",
              background: designMode === 'modern' ? "white" : "#0f172a",
              color: designMode === 'modern' ? "#000" : "white",
              fontSize: 14,
              fontFamily: "inherit",
              transition: "all 0.2s ease",
              outline: "none"
            }}
            onKeyDown={(e: React.KeyboardEvent<HTMLInputElement>) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSendMessage(); } }}
            onKeyDown={(e: React.KeyboardEvent<HTMLInputElement>) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSendMessage(); } }}
            disabled={loading || isShadowMode}
          />
          {isShadowMode && (
            <div className={`absolute inset-0 z-20 flex items-center justify-center backdrop-blur-[2px] rounded-lg border animate-in fade-in duration-300 ${designMode === 'modern' ? 'bg-blue-50/80 border-blue-200' : 'bg-slate-900/80 border-blue-500/30'}`}>
              <div className="flex items-center gap-2 px-4 py-2 rounded-full bg-blue-600 shadow-lg text-white font-bold text-xs uppercase tracking-widest animate-pulse">
                <Shield size={14} className="animate-spin-slow" />
                Security Pause — Awaiting Authorization
              </div>
            </div>
          )}
          {showHistory && (
            <div style={{
              maxHeight: "180px",
              overflowY: "auto",
              background: designMode === 'modern' ? "#fff" : "#1e293b",
              border: designMode === 'modern' ? "1px solid #e2e8f0" : "1px solid rgba(255,255,255,0.1)",
              borderRadius: 8,
              boxShadow: "0 4px 12px rgba(0, 0, 0, 0.2)",
              zIndex: 10
            }}>
              {queryHistory.length > 0 ? (
                <>
                  <div style={{
                    padding: "8px 12px",
                    borderBottom: designMode === 'modern' ? "1px solid #e2e8f0" : "1px solid rgba(255,255,255,0.1)",
                    fontWeight: 600,
                    fontSize: 12,
                    color: designMode === 'modern' ? "#64748b" : "#94a3b8",
                    background: designMode === 'modern' ? "#f8fafc" : "#0f172a"
                  }}>
                    Recent queries
                  </div>
                  {queryHistory
                    .filter(query => query.toLowerCase().includes(input.toLowerCase()))
                    .slice()
                    .reverse()
                    .map((query, idx, array) => (
                      <div
                        key={idx}
                        onMouseDown={() => setInput(query)}
                        style={{
                          padding: "10px 12px",
                          cursor: "pointer",
                          borderBottom: idx < array.length - 1 ? (designMode === 'modern' ? "1px solid #f1f5f9" : "1px solid rgba(255,255,255,0.05)") : "none",
                          fontSize: 13,
                          color: designMode === 'modern' ? "#1e293b" : "#f1f5f9",
                          transition: "all 0.2s ease"
                        }}
                        onMouseEnter={(e: React.MouseEvent<HTMLDivElement>) => e.currentTarget.style.background = designMode === 'modern' ? "#f8fafc" : "#0f172a"}
                        onMouseLeave={(e: React.MouseEvent<HTMLDivElement>) => e.currentTarget.style.background = "transparent"}
                      >
                        {query.length > 50 ? query.substring(0, 50) + "..." : query}
                      </div>
                    ))}
                  {queryHistory.filter(query => query.toLowerCase().includes(input.toLowerCase())).length === 0 && (
                    <div style={{
                      padding: "12px",
                      fontSize: 12,
                      color: "#94a3b8",
                      textAlign: "center"
                    }}>
                      No matching queries
                    </div>
                  )}
                </>
              ) : (
                <div style={{
                  padding: "12px",
                  fontSize: 12,
                  color: "#94a3b8",
                  textAlign: "center"
                }}>
                  No previous queries in this conversation
                </div>
              )}
            </div>
          )}
        </div>
        <div style={{ display: "flex", gap: 8 }}>
        {/* mic button removed — voice handled by the Call button in the header */}
          <button
            onClick={() => handleSendMessage()}
            style={{
              background: "linear-gradient(135deg, #3b82f6 0%, #2563eb 100%)",
              color: "#fff",
              border: "none",
              borderRadius: 8,
              padding: "12px 20px",
              fontWeight: 600,
              cursor: "pointer",
              fontSize: 14,
              transition: "all 0.3s ease",
              boxShadow: "0 2px 8px rgba(59, 130, 246, 0.2)",
              minWidth: 80
            }}
            disabled={loading || isShadowMode}
            onMouseEnter={(e: React.MouseEvent<HTMLButtonElement>) => e.currentTarget.style.boxShadow = "0 4px 12px rgba(59, 130, 246, 0.3)"}
            onMouseLeave={(e: React.MouseEvent<HTMLButtonElement>) => e.currentTarget.style.boxShadow = "0 2px 8px rgba(59, 130, 246, 0.2)"}
            title="Send message (Shift+Enter for new line)"
          >
            {loading ? "..." : (isShadowMode ? "Locked" : "Send")}
          </button>
        </div>
      </div>

      {/* Footer */}
      <div style={{
        borderTop: designMode === 'modern' ? "1px solid #e2e8f0" : "1px solid rgba(255,255,255,0.1)",
        padding: "12px 24px",
        background: designMode === 'modern' ? "#f8fafc" : "#0f172a",
        display: "flex",
        gap: 12,
        justifyContent: "flex-end"
      }}>
        <button
          onClick={clearChat}
          style={{
            background: "transparent",
            border: "1px solid #e2e8f0",
            color: "#64748b",
            padding: "6px 12px",
            borderRadius: 6,
            cursor: "pointer",
            fontSize: 13,
            fontWeight: 500,
            transition: "all 0.2s ease"
          }}
          onMouseEnter={(e: React.MouseEvent<HTMLButtonElement>) => {
            e.currentTarget.style.background = "#f1f5f9";
            e.currentTarget.style.color = "#1e293b";
          }}
          onMouseLeave={(e: React.MouseEvent<HTMLButtonElement>) => {
            e.currentTarget.style.background = "transparent";
            e.currentTarget.style.color = "#64748b";
          }}
          title="Clear conversation history"
        >
          Clear
        </button>
      </div>
      {isListening && (
        <style>{`
          @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.6; }
          }
          @keyframes fadeIn {
            from { opacity: 0; transform: translateY(-5px); }
            to { opacity: 1; transform: translateY(0); }
          }
          @keyframes spin-slow {
            from { transform: rotate(0deg); }
            to { transform: rotate(360deg); }
          }
        `}</style>
      )}
      {/* Knowledge Connectors Modal */}
      {showSyncModal && (
        <div style={{
          position: "fixed", inset: 0, zIndex: 100,
          background: designMode === 'modern' ? "rgba(0,0,0,0.4)" : "rgba(0,0,0,0.8)", 
          backdropFilter: "blur(4px)",
          display: "flex", alignItems: "center", justifyContent: "center",
          padding: 24, animation: "fadeIn 0.2s ease"
        }} onClick={() => setShowSyncModal(false)}>
          <div style={{ width: "100%", maxWidth: 500 }} onClick={e => e.stopPropagation()}>
            <KnowledgeConnectors 
              botId={botId} 
              tenantId={user?.tenant_id || `tenant_default`} 
              onSyncStarted={fetchDataSources}
            />
          </div>
        </div>
      )}

      <ConfirmModal
        isOpen={!!deleteConvId}
        title="Delete Conversation?"
        message="Are you sure you want to delete this conversation? This action cannot be undone."
        confirmLabel="Delete"
        variant="danger"
        onConfirm={confirmDeleteConversation}
        onCancel={() => setDeleteConvId(null)}
      />
    </div>
  );
}
