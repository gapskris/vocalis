import React, { useEffect, useRef, useState } from "react";
import { useVoice } from "./useVoice";

type Message = { id: string; role: "user" | "assistant"; text: string; source?: string; isHtml?: boolean };

const parseMarkdown = (text: string) => {
  if (!text) return "";
  let parsed = text.replace(/([^\n:])\s+([\*\-])\s/g, '$1\n$2 ');
  parsed = parsed.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  const lines = parsed.split('\n');
  let inList = false;
  let out = [];
  for (let i = 0; i < lines.length; i++) {
    let line = lines[i].trim();
    if (line.match(/^[\*\-]\s/)) {
      if (!inList) { inList = true; out.push('<ul style="list-style-type: disc; margin-left: 20px; margin-top: 8px; margin-bottom: 8px; padding-left: 4px; display: flex; flex-direction: column; gap: 4px;">'); }
      out.push(`<li>${line.substring(2)}</li>`);
    } else {
      if (inList) { inList = false; out.push('</ul>'); }
      if (line) out.push(line.startsWith('<strong>') && line.endsWith('</strong>') ? `<p style="margin-top: 12px; margin-bottom: 4px;">${line}</p>` : `<p style="margin-bottom: 4px;">${line}</p>`);
    }
  }
  if (inList) out.push('</ul>');
  return out.join('');
};

const createMarkup = (html: string) => {
  return { __html: parseMarkdown(html) };
};

export default function Widget({
  tenantId = "default",
  botId = "1",
  baseUrl = "http://localhost:8003",
  sseUrl,
  wsUrl,
  onEvent,
}: {
  tenantId?: string;
  botId?: string;
  baseUrl?: string;
  sseUrl?: string;
  wsUrl?: string;
  onEvent?: (name: string, payload?: any) => void;
}) {
  const storageKey = `vocalis:widget:${botId}:convos`;
  const [messages, setMessages] = useState<Message[]>(() => {
    if (typeof window !== "undefined") {
      const saved = sessionStorage.getItem(storageKey);
      return saved ? JSON.parse(saved) : [];
    }
    return [];
  });
  const [input, setInput] = useState("");
  const [isOpen, setIsOpen] = useState(false);
  const [isFullScreen, setIsFullScreen] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [botConfig, setBotConfig] = useState<{name?: string, description?: string} | null>(null);

  // Persist messages to sessionStorage
  useEffect(() => {
    if (typeof window !== "undefined") {
      sessionStorage.setItem(storageKey, JSON.stringify(messages));
    }
  }, [messages, storageKey]);

  // Initialize Voice Hook
  const { callState, isListening, isProcessing, toggleCall, conversationIdRef, updateConversationId } = useVoice({
    botId,
    baseUrl,
    onTranscript: (t) => setInput(t),
    onSpeechProcessed: (result) => {
      if (result.user_text) {
        setMessages(m => [...m, { id: Date.now().toString(), role: "user", text: result.user_text }]);
      }
      if (result.ai_text) {
        setMessages(m => [...m, { id: Date.now().toString(), role: "assistant", text: result.ai_text, source: result.source }]);
      }
    }
  });

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, callState, isProcessing]);

  useEffect(() => {
    // Fetch initial config for bot name
    async function init() {
      try {
        const res = await fetch(`${baseUrl}/api/public/bots/${botId}/config`);
        if (res.ok) {
           const data = await res.json();
           setBotConfig(data);
           // Only add description if there are no messages (first time load)
           if (data.description && messages.length === 0) {
             setMessages([{ id: "0", role: "assistant", text: data.description }]);
           }
        }
      } catch (e) {}
    }
    init();
  }, [botId, baseUrl]);

  const send = async () => {
    const text = input.trim();
    if (!text) return;
    setInput("");

    const userMsg: Message = { id: Date.now().toString(), role: "user", text };
    setMessages(m => [...m, userMsg]);

    const typingMsgId = Date.now().toString() + "_bot";
    setMessages(m => [...m, { id: typingMsgId, role: "assistant", text: "..." }]);

    try {
      const payload = {
        query: text,
        conversation_id: conversationIdRef.current ? parseInt(conversationIdRef.current) : null,
      };

      const res = await fetch(`${baseUrl}/api/public/bots/${botId}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });

      if (!res.ok) throw new Error("Failed");

      const reader = res.body?.getReader();
      const decoder = new TextDecoder();
      let fullText = "";
      let source = "General AI Knowledge";

      if (reader) {
        setMessages(m => m.map(x => x.id === typingMsgId ? { ...x, text: "", isHtml: true } : x));
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          const chunk = decoder.decode(value);
          const lines = chunk.split("\n");
          for (const line of lines) {
            if (line.startsWith("data:")) {
              try {
                const data = JSON.parse(line.substring(5));
                if (data.text) {
                  fullText += data.text;
                  // We parse fullText incrementally so bullets show during typing!
                  setMessages(m => m.map(x => x.id === typingMsgId ? { ...x, text: fullText, isHtml: true } : x));
                }
                if (data.data_source) source = data.data_source;
                else if (data.source) source = data.source;
                if (data.conversation_id) updateConversationId(data.conversation_id.toString());
              } catch(e) {}
            }
          }
        }
        setMessages(m => m.map(x => x.id === typingMsgId ? { ...x, source, isHtml: true, text: fullText } : x));
      }
    } catch (err) {
      setMessages(m => m.map(x => x.id === typingMsgId ? { ...x, text: "Error sending message." } : x));
    }
  };

  // 1. Floating Closed State
  if (!isOpen) {
    return (
      <button 
        onClick={() => setIsOpen(true)}
        className="fixed bottom-6 right-6 w-16 h-16 bg-blue-600 rounded-full flex items-center justify-center shadow-2xl hover:scale-105 hover:shadow-blue-500/50 transition-all z-[9999]"
      >
        <svg className="w-8 h-8 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
        </svg>
      </button>
    );
  }

  // 2. Open Chat Window (Exact match to Dashboard UI)
  return (
    <div className={`fixed bg-white shadow-2xl z-[9999] flex flex-col font-sans transition-all duration-300 ease-in-out border border-gray-200 ${
      isFullScreen 
        ? "inset-0 w-full h-full rounded-none" 
        : "bottom-6 right-6 w-[400px] h-[650px] rounded-2xl overflow-hidden"
    }`}>
      
      {/* Header */}
      <div className="px-5 py-4 flex items-center justify-between bg-blue-600 text-white shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-[10px] bg-white text-blue-600 flex items-center justify-center shadow-inner overflow-hidden shrink-0 font-bold">
            <img src="/bot-icon-clean.png" alt="Bot" className="w-8 h-8 object-contain" onError={e => e.currentTarget.style.display = 'none'} />
          </div>
          <div>
            <div className="font-bold text-[15px] leading-tight">{botConfig?.name || "Vocalis AI"}</div>
            <div className="text-xs text-blue-200 font-medium">Active Now</div>
          </div>
        </div>
        
        <div className="flex gap-2 items-center">
          {/* Voice Call Button (Dashboard Match) */}
          <button 
            onClick={toggleCall}
            className={`p-2 rounded-lg transition-all border flex items-center justify-center ${
              callState === 'connected' 
              ? "bg-red-500 border-red-400 text-white animate-pulse" 
              : callState === 'ringing'
              ? "bg-yellow-500 border-yellow-400 text-white animate-bounce"
              : "bg-blue-500/20 border-white/20 hover:bg-blue-500/40 text-white"
            }`}
          >
            {callState !== 'idle' ? (
              <svg className="w-[18px] h-[18px]" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 8l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2M5 3a2 2 0 00-2 2v1c0 8.284 6.716 15 15 15h1a2 2 0 002-2v-3.28a1 1 0 00-.684-.948l-4.493-1.498a1 1 0 00-1.21.502l-1.13 2.257a11.042 11.042 0 01-5.516-5.516l2.257-1.13a1 1 0 00.502-1.21L9.22 3.684A1 1 0 008.27 3H5z" /></svg>
            ) : (
              <svg className="w-[18px] h-[18px]" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z" /></svg>
            )}
          </button>
          
          <button className="p-2 border border-white/20 hover:bg-white/10 rounded-lg flex items-center justify-center transition-colors" onClick={() => setIsFullScreen(!isFullScreen)}>
            {isFullScreen ? (
              <svg className="w-[18px] h-[18px]" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 8V4m0 0h4M4 4l5 5m11-1V4m0 0h-4m4 0l-5 5M4 16v4m0 0h4m-4 0l5-5m11 5l-5-5m5 5v-4m0 4h-4" /></svg>
            ) : (
              <svg className="w-[18px] h-[18px]" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 3H5a2 2 0 00-2 2v3m18 0V5a2 2 0 00-2-2h-3m0 18h3a2 2 0 002-2v-3M3 16v3a2 2 0 002 2h3" /></svg>
            )}
          </button>
          
          <button className="p-2 border border-white/20 hover:bg-white/10 rounded-lg flex items-center justify-center transition-colors" onClick={() => setIsOpen(false)}>
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
          </button>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-gray-50/50">
        {messages.map((m, i) => (
          <div key={i} className={`flex flex-col gap-1 w-full ${m.role === "user" ? "items-end" : "items-start"}`}>
            {m.role === 'assistant' && (
              <div className="text-xs font-semibold text-gray-500 mb-0.5 ml-1">{botConfig?.name || "Vocalis AI"}</div>
            )}
            <div className={`
              px-4 py-3 text-[14.5px] leading-relaxed shadow-sm max-w-[85%]
              ${m.role === 'user' 
                ? 'bg-blue-600 text-white rounded-2xl rounded-tr-sm' 
                : m.text === "..." 
                  ? 'bg-white text-gray-400 border border-gray-100 rounded-2xl rounded-tl-sm w-16 flex justify-center items-center h-10' 
                  : m.id === "0"
                    ? 'bg-white text-gray-800 border border-gray-200 rounded-2xl w-full max-w-[95%] shadow-sm'
                    : 'bg-white text-gray-800 border border-gray-100 rounded-2xl rounded-tl-sm'
              }
            `}>
              {m.text === "..." ? (
                 <div className="flex space-x-1 items-center">
                    <div className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: "-0.3s"}}></div>
                    <div className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: "-0.15s"}}></div>
                    <div className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce"></div>
                 </div>
              ) : m.isHtml ? (
                 <div dangerouslySetInnerHTML={createMarkup(m.text)} className="break-words" />
              ) : (
                <div className="break-words whitespace-pre-wrap">{m.text}</div>
              )}
            </div>
            
            {m.role === "assistant" && m.source && m.id !== "0" && (
              <div className={`mt-0.5 ml-1 text-[9px] px-1.5 py-0.5 rounded font-bold uppercase tracking-tight w-fit
                  ${m.source.includes("Knowledge") ? "bg-emerald-50 text-emerald-700 border border-emerald-100" : "bg-orange-50 text-orange-700 border border-orange-100"}
              `}>
                {m.source}
              </div>
            )}
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Voice Status Indicator (if using push-to-talk / active processing) */}
      {(callState === 'connected' || isProcessing || isListening) && (
        <div className="px-4 py-2 bg-blue-50 border-t border-blue-100 flex items-center justify-between shadow-inner">
           <div className="flex items-center gap-2">
             {isListening ? (
               <><div className="w-2 h-2 rounded-full bg-red-500 animate-ping"></div><span className="text-xs font-semibold text-red-600">Listening...</span></>
             ) : isProcessing ? (
               <><div className="w-2 h-2 rounded-full bg-blue-500 animate-bounce"></div><span className="text-xs font-semibold text-blue-600">Processing...</span></>
             ) : (
               <><div className="w-2 h-2 rounded-full bg-emerald-500"></div><span className="text-xs font-semibold text-emerald-600">Call Connected</span></>
             )}
           </div>
           {callState === 'connected' && (
              <button className="text-[10px] font-bold text-red-600 uppercase hover:underline" onClick={toggleCall}>End Call</button>
           )}
        </div>
      )}

      {/* Input Area */}
      <div className="p-3 bg-white border-t border-gray-100 flex gap-2 items-center">
        <input 
          className="flex-1 bg-gray-50 border border-gray-200 focus:bg-white focus:border-blue-500 focus:ring-1 focus:ring-blue-500 rounded-lg px-4 py-3 text-[14px] outline-none transition-all" 
          value={input} 
          onChange={(e) => setInput(e.target.value)} 
          onKeyDown={e => e.key === 'Enter' && send()}
          placeholder="Type your message..." 
        />
        <button 
          className="w-11 h-11 bg-blue-600 hover:bg-blue-700 text-white rounded-lg flex items-center justify-center transition-colors flex-shrink-0 shadow-sm" 
          onClick={send}
        >
          <svg className="w-5 h-5 ml-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
             <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
          </svg>
        </button>
      </div>
    </div>
  );
}
