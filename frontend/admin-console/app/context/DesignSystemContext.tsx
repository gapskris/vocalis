'use client';
import { createContext, useContext, useState, useEffect, ReactNode } from 'react';

type DesignMode = 'classic' | 'modern';
type Theme = 'light' | 'dark';

interface DesignSystemContextType {
  designMode: DesignMode;
  theme: Theme;
  toggleDesignMode: () => void;
  toggleTheme: () => void;
  setDesignMode: (mode: DesignMode) => void;
  setTheme: (theme: Theme) => void;
}

const DesignSystemContext = createContext<DesignSystemContextType | undefined>(undefined);

export function DesignSystemProvider({ children }: { children: ReactNode }) {
  const [designMode, setDesignModeState] = useState<DesignMode>(() => {
    if (typeof window === 'undefined') return 'classic';
    const saved = localStorage.getItem('design-mode') as DesignMode;
    return saved === 'modern' ? 'modern' : 'classic';
  });

  const [theme, setThemeState] = useState<Theme>(() => {
    if (typeof window === 'undefined') return 'dark';
    const saved = localStorage.getItem('theme') as Theme;
    return (saved === 'light' || saved === 'dark') ? saved : 'dark';
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-design-mode', designMode);
  }, [designMode]);

  useEffect(() => {
    if (theme === 'dark') {
      document.documentElement.classList.add('dark');
      document.documentElement.classList.remove('light');
    } else {
      document.documentElement.classList.add('light');
      document.documentElement.classList.remove('dark');
    }
    localStorage.setItem('theme', theme);
  }, [theme]);

  const setDesignMode = (mode: DesignMode) => {
    setDesignModeState(mode);
    localStorage.setItem('design-mode', mode);
  };

  const setTheme = (newTheme: Theme) => {
    setThemeState(newTheme);
  };

  const toggleDesignMode = () => {
    setDesignMode(designMode === 'classic' ? 'modern' : 'classic');
  };

  const toggleTheme = () => {
    setTheme(theme === 'light' ? 'dark' : 'light');
  };

  return (
    <DesignSystemContext.Provider value={{ 
      designMode, 
      theme, 
      toggleDesignMode, 
      toggleTheme, 
      setDesignMode, 
      setTheme 
    }}>
      {children}
    </DesignSystemContext.Provider>
  );
}

export function useDesignSystem() {
  const context = useContext(DesignSystemContext);
  if (context === undefined) {
    throw new Error('useDesignSystem must be used within a DesignSystemProvider');
  }
  return context;
}
