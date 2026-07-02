import React, { useEffect, useRef, useState } from "react";
import { X, MessageSquare, Send, ShoppingCart, Tag, ExternalLink } from "lucide-react";

type Message = { id: string; role: "user" | "assistant"; text: string; source?: string };

export default function Widget({
  tenantId = "default",
  sseUrl,
  wsUrl,
  onEvent,
  config,
  onClose,
}: {
  tenantId?: string;
  sseUrl?: string;
  wsUrl?: string;
  onEvent?: (name: string, payload?: unknown) => void;
  config?: { name?: string; description?: string };
  onClose?: () => void;
}) {
  const [messages, setMessages] = useState<Message[]>(() => {
    if (typeof window === "undefined") return [];
    try {
      const raw = sessionStorage.getItem(`vocalis:${tenantId}:convos`);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  });
  const [input, setInput] = useState("");
  // Removed unused uploadName state
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (typeof window !== "undefined") {
      sessionStorage.setItem(`vocalis:${tenantId}:convos`, JSON.stringify(messages));
    }
  }, [messages, tenantId]);

  // Ref to track current stream
  const streamIdRef = useRef<string | null>(null);

  useEffect(() => {
    if (wsUrl) {
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;
      ws.onmessage = (ev) => {
        let text = ev.data;
        let sourceVal: string | undefined = undefined;
        try {
          const data = JSON.parse(ev.data);
          text = data.text !== undefined ? data.text : (data.answer !== undefined ? data.answer : ev.data);
          sourceVal = data.data_source || data.source;
        } catch (e) {}

        setMessages((m) => {
          const last = m[m.length - 1];
          if (last && last.role === "assistant" && streamIdRef.current === last.id) {
            return m.map(msg => msg.id === last.id ? { ...msg, text: msg.text + text, source: sourceVal || msg.source } : msg);
          } else {
            const id = Date.now().toString();
            streamIdRef.current = id;
            return [...m, { id, role: "assistant", text, source: sourceVal }];
          }
        });
      };
      return () => ws.close();
    }
  }, [wsUrl]);

  // SSE listener helper
  useEffect(() => {
    if (sseUrl) {
      const es = new EventSource(sseUrl);
      es.onmessage = (ev) => {
        let text = ev.data;
        let sourceVal: string | undefined = undefined;
        try {
          const data = JSON.parse(ev.data);
          text = data.text !== undefined ? data.text : (data.answer !== undefined ? data.answer : ev.data);
          sourceVal = data.data_source || data.source;
        } catch (e) {}

        setMessages((prev) => {
          const lastMsg = prev[prev.length - 1];
          if (lastMsg && lastMsg.role === "assistant" && streamIdRef.current === lastMsg.id) {
            return prev.map((m) =>
              m.id === streamIdRef.current ? { ...m, text: m.text + text, source: sourceVal || m.source } : m
            );
          } else {
            const newId = Date.now().toString();
            streamIdRef.current = newId;
            return [...prev, { id: newId, role: "assistant", text, source: sourceVal }];
          }
        });
      };
      es.onerror = () => { streamIdRef.current = null; };
      return () => es.close();
    }
  }, [sseUrl]);

  const send = () => {
    if (!input) return;
    const userMsg = { id: Date.now().toString(), role: "user" as const, text: input };
    setMessages((m) => [...m, userMsg]);
    setInput("");
    onEvent?.("message_sent", { tenantId, text: userMsg.text });

    // If WebSocket is available, send the message and await streaming responses from server
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "message", text: userMsg.text }));
      return;
    }

    // Fallback: simulate streaming assistant reply
    let i = 0;
    const text = "This is a streamed reply from the widget (simulated).";
    const id = Date.now().toString();
    setMessages((m) => [...m, { id, role: "assistant", text: "" }]);
    const iv = setInterval(() => {
      i += 5;
      setMessages((cur) => cur.map((msg) => (msg.id === id ? { ...msg, text: text.slice(0, Math.min(i, text.length)) } : msg)));
      if (i >= text.length) clearInterval(iv);
    }, 120);
  };

  const renderProcessedText = (text: string) => {
    if (!text) return null;
    const parts = text.split(/(\*\*.*?\*\*)/g);
    return parts.map((part, index) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return <strong key={index} className="font-bold text-blue-700">{part.slice(2, -2)}</strong>;
      }
      return part;
    });
  };

  const renderMessageContent = (msg: Message) => {
    const text = msg.text;
    
    // 1. Check for [PRODUCT_CARD: {...}]
    const productCardRegex = /\[PRODUCT_CARD: ({.*?})\]/g;
    const productMatches = [...text.matchAll(productCardRegex)];
    
    if (productMatches.length > 0) {
      return (
        <div className="space-y-3">
          <p className="whitespace-pre-wrap">{text.replace(productCardRegex, "").trim()}</p>
          <div className="grid grid-cols-1 gap-3">
            {productMatches.map((match, idx) => {
              try {
                // Pre-process common JSON issues in LLM output
                const cleanJson = match[1].replace(/'/g, '"').replace(/([{,])\s*(\w+):/g, '$1"$2":');
                const data = JSON.parse(cleanJson);
                return (
                  <div key={idx} className="bg-white border border-gray-100 rounded-xl overflow-hidden shadow-sm hover:shadow-md transition-all group">
                    {data.image && data.image !== "URL" && (
                      <div className="h-32 bg-slate-50 overflow-hidden relative">
                        <img 
                          src={data.image} 
                          alt={data.name} 
                          className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500" 
                        />
                        <div className="absolute top-2 right-2 bg-white/90 backdrop-blur-sm px-2 py-0.5 rounded-full shadow-sm">
                           <span className="text-blue-600 font-bold text-[10px]">{data.price}</span>
                        </div>
                      </div>
                    )}
                    <div className="p-3">
                      <div className="flex justify-between items-start mb-2">
                        <h4 className="font-bold text-sm text-slate-800 leading-tight">{data.name}</h4>
                        {!data.image && <span className="text-blue-600 font-bold text-xs shrink-0 ml-2">{data.price}</span>}
                      </div>
                      <button 
                        onClick={() => {
                          setInput(`I'm interested in the ${data.name}. Tell me more!`);
                          // Optional: Auto-send could be triggered here
                        }}
                        className="w-full py-2 bg-blue-50 text-blue-600 text-[10px] font-bold rounded-lg uppercase tracking-wider hover:bg-blue-600 hover:text-white transition-all flex items-center justify-center gap-1.5"
                      >
                        <Tag size={12} />
                        View Details
                      </button>
                    </div>
                  </div>
                );
              } catch (e) { 
                console.error("Failed to parse product data:", e);
                return null; 
              }
            })}
          </div>
        </div>
      );
    }

    // 2. Check for [BUY_BUTTON: url]
    const buyButtonRegex = /\[BUY_BUTTON: (.*?)\]/g;
    const buyMatches = [...text.matchAll(buyButtonRegex)];
    if (buyMatches.length > 0) {
      return (
        <div className="space-y-4">
          <p className="whitespace-pre-wrap">{text.replace(buyButtonRegex, "").trim()}</p>
          {buyMatches.map((match, idx) => (
            <a 
              key={idx}
              href={match[1]} 
              target="_blank" 
              rel="noopener noreferrer"
              className="flex items-center justify-center gap-2 w-full py-3.5 bg-gradient-to-r from-emerald-500 to-green-600 text-white font-bold rounded-xl shadow-lg hover:shadow-emerald-200/50 hover:-translate-y-0.5 transition-all active:scale-[0.98]"
            >
              <ShoppingCart size={18} />
              <span>Complete Purchase</span>
              <ExternalLink size={14} className="opacity-50" />
            </a>
          ))}
        </div>
      );
    }

    return <div className="whitespace-pre-wrap break-words leading-relaxed">{renderProcessedText(text)}</div>;
  };

  return (
    <div className="fixed bottom-4 right-4 w-80 sm:w-96 bg-white border rounded-xl shadow-2xl flex flex-col z-50 overflow-hidden font-sans border-blue-100">
      <div className="bg-gradient-to-r from-blue-600 to-blue-500 text-white p-4 flex justify-between items-center shadow-md">
        <div>
          <h3 className="font-bold text-lg leading-tight">{config?.name || "Chat Assistant"}</h3>
          <p className="text-[11px] opacity-80 uppercase tracking-widest font-semibold">Live Support</p>
        </div>
        <button onClick={onClose} className="hover:bg-white/20 rounded-full p-1 transition-colors">
          <X size={20} />
        </button>
      </div>

      <div className="flex-1 p-4 overflow-y-auto bg-slate-50/50 space-y-4 min-h-[350px] max-h-[450px]">
        {messages.length === 0 && (
          <div className="text-center py-10">
            <div className="bg-blue-50 w-12 h-12 rounded-full flex items-center justify-center mx-auto mb-3">
              <MessageSquare className="text-blue-500" size={24} />
            </div>
            <p className="text-gray-500 text-sm italic">{config?.description || "How can I help you today?"}</p>
          </div>
        )}
        {messages.map((m, i) => (
          <div key={m.id || i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm shadow-sm ${
              m.role === 'user' 
                ? 'bg-blue-600 text-white rounded-tr-none' 
                : 'bg-white border border-gray-100 text-gray-800 rounded-tl-none'
            }`}>
              <div className="whitespace-pre-wrap break-words leading-relaxed">
                {renderMessageContent(m)}
              </div>
              {m.role === 'assistant' && m.source && (
                <div className="mt-2 text-[9px] font-bold text-blue-500/70 uppercase tracking-wider border-t border-gray-50 pt-1">
                  Source: {m.source}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>

      <div className="p-4 bg-white border-t border-gray-100">
        <div className="flex gap-2 bg-gray-50 rounded-full px-4 py-1.5 focus-within:ring-2 focus-within:ring-blue-100 transition-all border border-gray-100">
          <input
            className="flex-1 bg-transparent border-none focus:outline-none py-2 text-sm text-gray-700 placeholder:text-gray-400"
            placeholder="Type your message..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={(e) => e.key === "Enter" && send()}
          />
          <button
            onClick={send}
            disabled={!input.trim()}
            className="text-blue-600 disabled:text-gray-300 transition-colors p-1"
          >
            <Send size={20} />
          </button>
        </div>
        <p className="text-[10px] text-center text-gray-400 mt-3 font-medium">Powered by Vocalis AI</p>
      </div>
    </div>
  );
}
