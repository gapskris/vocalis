"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { fetchWithAuth } from "@/lib/api";

export interface Message {
  role: string;
  text: string;
  source?: string;
  created_at?: string;
  error?: boolean;
}

export interface BotConversation {
  id: number;
  title: string | null;
  created_at: string;
  updated_at: string;
}

interface UseConversationsProps {
  botId: number;
  initialConversationId?: number | null;
  isNewChat?: boolean;
}

export function useConversations({ botId, initialConversationId, isNewChat }: UseConversationsProps) {
  const [conversationId, setConversationId] = useState<number | null>(isNewChat ? null : (initialConversationId ?? null));
  const [botConversations, setBotConversations] = useState<BotConversation[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [userRating, setUserRating] = useState<number | null>(null);
  const [userComment, setUserComment] = useState("");
  const [feedbackSubmitted, setFeedbackSubmitted] = useState(false);
  const [queryHistory, setQueryHistory] = useState<string[]>([]);
  
  const conversationIdRef = useRef<number | null>(conversationId);

  useEffect(() => {
    conversationIdRef.current = conversationId;
  }, [conversationId]);

  const loadConversation = useCallback(async (convId: number) => {
    try {
      const backendUrl = "/api/proxy";
      const response = await fetchWithAuth(`${backendUrl}/api/conversations/${convId}/messages`, {
        method: 'GET'
      });

      if (response.ok) {
        const dbMessages = await response.json();
        const loadedMessages = dbMessages.map((msg: any) => ({
          role: msg.role,
          text: msg.content,
          source: msg.data_source,
          created_at: msg.created_at
        }));
        setMessages(loadedMessages);
        
        // Load feedback
        const convResponse = await fetchWithAuth(`${backendUrl}/api/conversations/${convId}`, {
          method: 'GET'
        });
        if (convResponse.ok) {
          const convData = await convResponse.json();
          if (convData.user_feedback) {
            setUserRating(convData.user_feedback.rating);
            setUserComment(convData.user_feedback.comment || "");
            setFeedbackSubmitted(true);
          } else {
            setUserRating(null);
            setUserComment("");
            setFeedbackSubmitted(false);
          }
        }
        
        // Extract query history
        const queries = loadedMessages
          .filter((msg: any) => msg.role === 'user')
          .map((msg: any) => msg.text);
          
        const uniqueQueries = queries.reduce((acc: string[], curr: string) => {
           const filtered = acc.filter(q => q !== curr);
           return [...filtered, curr];
        }, []);
        
        setQueryHistory(uniqueQueries);
      }
    } catch (error) {
      console.error("Error loading conversation:", error);
    }
  }, []);

  const loadBotConversations = useCallback(async (explicitConvId?: number | null) => {
    console.log(`[useConversations] loadBotConversations called with explicitConvId: ${explicitConvId}, isNewChat: ${isNewChat}`);
    try {
      const backendUrl = "/api/proxy";
      const response = await fetchWithAuth(`${backendUrl}/api/bots/${botId}/conversations`, {
        method: 'GET'
      });

      if (response.ok) {
        const conversations = await response.json();
        setBotConversations(conversations);
        
        // Use explicit ID if provided, otherwise fall back to the Ref (state)
        const currentId = explicitConvId !== undefined ? explicitConvId : conversationIdRef.current;
        console.log(`[useConversations] currentId determined as: ${currentId}`);
        
        if (!currentId && !isNewChat && conversations.length > 0) {
          const mostRecent = conversations[0];
          console.log(`[useConversations] Auto-loading latest conversation: ${mostRecent.id}`);
          setConversationId(mostRecent.id);
          // The message loading will be handled by the conversationId observer effect
        } else {
          console.log(`[useConversations] Skipping auto-load. currentId: ${currentId}, isNewChat: ${isNewChat}`);
        }
      }
    } catch (error) {
      console.error('Error loading bot conversations:', error);
    }
  }, [botId, isNewChat]); // Fix stale closure

  const createNewConversation = useCallback(async () => {
    try {
      const backendUrl = "/api/proxy";
      const response = await fetchWithAuth(`${backendUrl}/api/conversations`, {
        method: 'POST',
        body: JSON.stringify({ bot_id: botId })
      });

      if (response.ok) {
        const conversation = await response.json();
        setConversationId(conversation.id);
        await loadBotConversations();
        return conversation.id as number;
      }
    } catch (error) {
      console.error('Error creating conversation:', error);
    }
    return null;
  }, [botId, loadBotConversations]);

  const selectConversation = (convId: number) => {
    setConversationId(convId);
    loadConversation(convId);
  };

  const submitFeedback = async (rating: number, comment: string) => {
    if (!conversationId) return false;
    try {
      const backendUrl = "/api/proxy";
      const response = await fetchWithAuth(`${backendUrl}/api/conversations/${conversationId}/feedback`, {
        method: 'POST',
        body: JSON.stringify({ rating, comment })
      });

      if (response.ok) {
        setFeedbackSubmitted(true);
        setUserRating(rating);
        setUserComment(comment);
        return true;
      }
    } catch (error) {
      console.error('Error submitting feedback:', error);
    }
    return false;
  };

  const deleteConversation = async (convId: number) => {
    try {
      const backendUrl = "/api/proxy";
      const response = await fetchWithAuth(`${backendUrl}/api/conversations/${convId}`, {
        method: 'DELETE'
      });

      if (response.ok) {
        setBotConversations(prev => prev.filter(c => c.id !== convId));
        if (conversationId === convId) {
          setConversationId(null);
          setMessages([]);
          setQueryHistory([]);
          setFeedbackSubmitted(false);
          setUserRating(null);
          setUserComment("");
        }
        return true;
      }
    } catch (error) {
      console.error('Error deleting conversation:', error);
    }
    return false;
  };

  const renameConversation = async (convId: number, newTitle: string) => {
    try {
      const backendUrl = "/api/proxy";
      const response = await fetchWithAuth(`${backendUrl}/api/conversations/${convId}`, {
        method: 'PATCH',
        body: JSON.stringify({ title: newTitle })
      });

      if (response.ok) {
        setBotConversations(prev => prev.map(c => 
          c.id === convId ? { ...c, title: newTitle } : c
        ));
        return true;
      }
    } catch (error) {
      console.error('Error renaming conversation:', error);
    }
    return false;
  };

  const saveMessage = useCallback(async (role: string, content: string, convId?: number | null) => {
    const targetId = convId || conversationIdRef.current;
    if (!targetId) return;

    try {
      const backendUrl = "/api/proxy";
      await fetchWithAuth(`${backendUrl}/api/conversations/${targetId}/messages`, {
        method: 'POST',
        body: JSON.stringify({ role, content })
      });

      if (role === 'user') {
        setQueryHistory(prev => {
          const filtered = prev.filter(q => q !== content);
          return [...filtered, content];
        });
      }
    } catch (error) {
      console.error('Error saving message:', error);
    }
  }, [conversationIdRef]);

  // Effect 1: Load message history whenever the conversation ID changes
  useEffect(() => {
    if (conversationId) {
      loadConversation(conversationId);
    } else {
      setMessages([]);
    }
  }, [conversationId, loadConversation]);

  // Effect 2: Handle Initial Bot Load and History Sync
  const lastBotIdRef = useRef<number | null>(null);
  
  useEffect(() => {
    if (!botId) return;

    // Check if the bot actually changed to avoid redundant resets
    const botChanged = botId !== lastBotIdRef.current;
    lastBotIdRef.current = botId;

    if (botChanged) {
        // Clear history for the new assistant
        setMessages([]);
        setQueryHistory([]);
        setFeedbackSubmitted(false);
        setUserRating(null);
        setUserComment("");
    }

    // Determine the ID to load (prioritizing initialConversationId if present)
    let targetId = initialConversationId || null;
    
    // STRICT OVERRIDE: If this is explicitly a new chat, nuke any target IDs.
    if (isNewChat) {
        targetId = null;
        conversationIdRef.current = null;
    }
    
    // Only update conversationId if it's different to avoid re-render loop
    if (targetId !== conversationIdRef.current) {
        setConversationId(targetId);
    }

    // Trigger history fetch and auto-load logic
    loadBotConversations(targetId);
  }, [botId, initialConversationId, isNewChat, loadBotConversations]);

  return {
    conversationId,
    conversationIdRef,
    botConversations,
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
    setConversationId,
    loadBotConversations,
    selectConversation,
    createNewConversation,
    loadConversation,
    submitFeedback,
    saveMessage,
    deleteConversation,
    renameConversation
  };
}
