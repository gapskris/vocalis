'use client';

import React, { createContext, useContext, useState, useCallback, useEffect } from 'react';
import { useAuth } from './AuthContext';

interface PulseState {
  currentTranscript: string;
  interruptionCount: number;
  lastInterruptionTime: string | null;
  isListening: boolean;
  systemHealth: {
    cpu: number;
    memory: number;
    latency: number;
    throughput: number;
    synergy: number;
  } | null;
}

interface PulseContextType extends PulseState {
  updateTranscript: (text: string) => void;
  recordInterruption: () => void;
  setListeningStatus: (status: boolean) => void;
  refreshHealth: () => Promise<void>;
}

const PulseContext = createContext<PulseContextType | undefined>(undefined);

export function PulseProvider({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<PulseState>({
    currentTranscript: "",
    interruptionCount: 0,
    lastInterruptionTime: null,
    isListening: false,
    systemHealth: null
  });

  const updateTranscript = useCallback((text: string) => {
    setState(prev => ({ ...prev, currentTranscript: text }));
  }, []);

  const recordInterruption = useCallback(() => {
    setState(prev => ({
      ...prev,
      interruptionCount: prev.interruptionCount + 1,
      lastInterruptionTime: new Date().toISOString().replace('T', ' ').substring(0, 19) + ' UTC'
    }));
  }, []);

  const setListeningStatus = useCallback((status: boolean) => {
    setState(prev => ({ ...prev, isListening: status }));
  }, []);

  const refreshHealth = useCallback(async () => {
    try {
      const { fetchWithAuth } = await import('@/lib/api');
      const resp = await fetchWithAuth('/api/proxy/api/system/health-stats');
      if (resp.ok) {
        const data = await resp.json();
        setState(prev => ({
          ...prev,
          systemHealth: {
            cpu: data.cpu_usage,
            memory: data.memory_usage,
            latency: data.latency_ms,
            throughput: data.throughput_gb,
            synergy: data.synergy_score
          }
        }));
      }
    } catch (err) {
      console.error("Pulse health fetch failed", err);
    }
  }, []);

  const { user } = useAuth();

  // Sync health telemetry every 30s - only if user is logged in
  useEffect(() => {
    if (!user) return;
    
    refreshHealth();
    const interval = setInterval(refreshHealth, 30000);
    return () => clearInterval(interval);
  }, [refreshHealth, user]);

  return (
    <PulseContext.Provider value={{ 
      ...state, 
      updateTranscript, 
      recordInterruption, 
      setListeningStatus,
      refreshHealth
    }}>
      {children}
    </PulseContext.Provider>
  );
}

export function usePulse() {
  const context = useContext(PulseContext);
  if (context === undefined) {
    throw new Error('usePulse must be used within a PulseProvider');
  }
  return context;
}
