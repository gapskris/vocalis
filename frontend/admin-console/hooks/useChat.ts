"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { fetchWithAuth } from "@/lib/api";
import { Message } from "./useConversations";

interface UseChatProps {
  botId: number;
  botName: string;
  conversationId: number | null;
  conversationIdRef: React.MutableRefObject<number | null>;
  setMessages: React.Dispatch<React.SetStateAction<Message[]>>;
  createNewConversation: () => Promise<number | null>;
  saveMessage: (role: string, content: string, convId?: number | null) => Promise<void>;
  onSpeak?: (text: string) => void;
}

export function useChat({ 
  botId, 
  botName, 
  conversationId, 
  conversationIdRef, 
  setMessages, 
  createNewConversation,
  saveMessage,
  onSpeak
}: UseChatProps) {
  const [loading, setLoading] = useState(false);
  const [isShadowMode, setIsShadowMode] = useState(false);
  const sendMessageRef = useRef<any>(null);

  // Keep refs to the passed-in callbacks so they never need to be
  // in the useCallback dependency array — this is the key to avoiding
  // the infinite re-render loop.
  const createNewConversationRef = useRef(createNewConversation);
  const saveMessageRef = useRef(saveMessage);

  useEffect(() => {
    createNewConversationRef.current = createNewConversation;
  }, [createNewConversation]);

  useEffect(() => {
    saveMessageRef.current = saveMessage;
  }, [saveMessage]);

  const sendMessage = useCallback(async (text: string) => {
    if (!text.trim()) return;
    
    setLoading(true);
    setIsShadowMode(false);
    const userMessage = text;
    
    setMessages(msgs => [...msgs, { role: "user", text: userMessage }]);
    
    let currentConvId = conversationIdRef.current;
    if (!currentConvId) {
      currentConvId = await createNewConversationRef.current();
      await new Promise(resolve => setTimeout(resolve, 50));
    }
    
    // Add placeholder for bot message
    setMessages(msgs => [...msgs, { role: "bot", text: "" }]);
    
    try {
      let res;
      let attempts = 0;
      const maxAttempts = 3;

      while (attempts < maxAttempts) {
        try {
          res = await fetchWithAuth("/api/proxy/api/rag_llm", {
            method: "POST",
            body: JSON.stringify({ 
              query: userMessage, 
              bot_id: botId, 
              bot_name: botName,
              conversation_id: currentConvId 
            }),
          });
          if (res.ok || res.status === 429) break;
          throw new Error(`HTTP error! status: ${res.status}`);
        } catch (err) {
          attempts++;
          if (attempts >= maxAttempts) throw err;
          await new Promise(resolve => setTimeout(resolve, 1000 * attempts));
        }
      }
      
      if (!res || !res.ok) {
          const errorText = res?.status === 429 
              ? "Rate limit exceeded. Please wait a minute before sending another message."
              : "Failed to connect to assistant. Please try again later.";
          
          setMessages(msgs => {
              const newMsgs = [...msgs];
              newMsgs[newMsgs.length - 1] = { role: "bot", text: errorText };
              return newMsgs;
          });
          setLoading(false);
          return;
      }
      
      const reader = res.body?.getReader();
      const decoder = new TextDecoder();
      let accumulatedText = "";
      let buffer = "";
      let currentEventType: string | null = null;
      
      if (reader) {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || "";
          
          for (const line of lines) {
            const trimmedLine = line.trim();
            if (!trimmedLine) {
                currentEventType = null;
                continue;
            }

            if (trimmedLine.startsWith('event: ')) {
              currentEventType = trimmedLine.slice(7).trim();
              if (currentEventType === 'done') break;
              if (currentEventType === 'ping') continue; // Ignore heartbeats
            } else if (trimmedLine.startsWith('data: ')) {
                let data = line.slice(6);
                
                if (currentEventType === 'metadata') {
                    try {
                      const parsed = JSON.parse(data.trim());
                      if (parsed.data_source) {
                         setMessages(msgs => {
                           if (msgs.length === 0) return msgs;
                           const lastIdx = msgs.length - 1;
                           if (msgs[lastIdx]?.role === 'bot' && msgs[lastIdx].source !== parsed.data_source) {
                             const newMsgs = [...msgs];
                             newMsgs[lastIdx] = { ...newMsgs[lastIdx], source: parsed.data_source };
                             return newMsgs;
                           }
                           return msgs;
                         });
                      }
                    } catch (e) {}
                    continue;
                }

                if (currentEventType === 'shadow_mode') {
                  setIsShadowMode(true);
                  setLoading(false);
                  
                  // Add a system-style message explaining the pause
                  setMessages(msgs => {
                    const newMsgs = [...msgs];
                    const lastIdx = newMsgs.length - 1;
                    if (newMsgs[lastIdx]?.role === 'bot') {
                      newMsgs[lastIdx] = { 
                        ...newMsgs[lastIdx], 
                        text: (newMsgs[lastIdx].text || "") + "\n\n🛡️ **SECURITY PAUSE**: This action requires administrator authorization. The agent will resume once approved."
                      };
                    }
                    return newMsgs;
                  });
                  return; // Stop processing the stream
                }
                
                let chunkText = data;
                try {
                  const parsed = JSON.parse(data.trim());
                  chunkText = parsed.text !== undefined ? parsed.text : data;
                } catch (e) {}
               
                const cleanData = chunkText.replace(/\\n/g, '\n'); 
                
                // NFR-MAINT-008: Check for mid-stream error tokens
                if (cleanData.includes("[STREAM_ERROR:")) {
                  setMessages(msgs => {
                    const newMsgs = [...msgs];
                    const lastIdx = newMsgs.length - 1;
                    newMsgs[lastIdx] = { 
                      ...newMsgs[lastIdx], 
                      text: (newMsgs[lastIdx].text || "") + cleanData,
                      error: true 
                    };
                    return newMsgs;
                  });
                  setLoading(false);
                  return;
                }

                const newAccumulated = accumulatedText + cleanData;
                
                if (newAccumulated !== accumulatedText) {
                  accumulatedText = newAccumulated;
                  setMessages(msgs => {
                    if (msgs.length === 0) return msgs;
                    const lastIdx = msgs.length - 1;
                    if (msgs[lastIdx]?.role === 'bot' && msgs[lastIdx].text !== accumulatedText) {
                      const newMsgs = [...msgs];
                      newMsgs[lastIdx] = { ...newMsgs[lastIdx], text: accumulatedText };
                      return newMsgs;
                    }
                    return msgs;
                  });
                }
            }
          }
          if (currentEventType === 'done') break;
        }

        // Detect premature stream end (no 'done' event)
        if (currentEventType !== 'done') {
           setMessages(msgs => {
             const newMsgs = [...msgs];
             const lastIdx = newMsgs.length - 1;
             newMsgs[lastIdx] = { 
               ...newMsgs[lastIdx], 
               text: (newMsgs[lastIdx].text || "") + "\n\n⚠️ [Connection lost mid-stream. Response may be incomplete.]",
               error: true 
             };
             return newMsgs;
           });
        }
        
        if (accumulatedText && onSpeak) {
          onSpeak(accumulatedText);
        }
      }
      
    } catch (err) {
      console.error("Error in sendMessage:", err);
      setMessages(msgs => {
        const newMsgs = [...msgs];
        newMsgs[newMsgs.length - 1] = { role: "bot", text: `Error: ${err}` };
        return newMsgs;
      });
    } finally {
      setLoading(false);
    }
  // Only primitive/stable deps — no function references that change every render
  }, [botId, botName, conversationIdRef, setMessages, onSpeak]);

  useEffect(() => {
    sendMessageRef.current = sendMessage;
  }, [sendMessage]);

  return {
    loading,
    isShadowMode,
    setIsShadowMode,
    sendMessage,
    setLoading
  };
}
