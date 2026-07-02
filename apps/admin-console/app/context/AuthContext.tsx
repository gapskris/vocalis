'use client';
import { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { useRouter } from 'next/navigation';

interface User {
  email: string;
  name: string;
}

interface AuthContextType {
  user: User | null;
  login: (email: string, password: string) => Promise<boolean>;
  signup: (name: string, email: string, password: string) => Promise<boolean>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const router = useRouter();

  useEffect(() => {
    const stored = localStorage.getItem('user');
    const tk = localStorage.getItem('token');
    if (stored) setUser(JSON.parse(stored));
    if (tk) setToken(tk);
  }, []);

  const BFF = process.env.NEXT_PUBLIC_BFF_URL ?? 'http://localhost:8003';

  async function login(email: string, password: string) {
    try {
      const res = await fetch(`${BFF}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });
      if (!res.ok) return false;
      const data = await res.json();
      const access = data.access_token ?? data.access;
      if (access) {
        const newUser: User = { email, name: email.split('@')[0] };
        setUser(newUser);
        setToken(access);
        localStorage.setItem('user', JSON.stringify(newUser));
        localStorage.setItem('token', access);
        return true;
      }
      return false;
    } catch (e) {
      return false;
    }
  }

  async function signup(name: string, email: string, password: string) {
    try {
      const res = await fetch(`${BFF}/auth/signup`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, email, password }),
      });
      if (!res.ok) return false;
      const data = await res.json();
      const access = data.access_token ?? data.access;
      if (access) {
        const newUser: User = { email, name };
        setUser(newUser);
        setToken(access);
        localStorage.setItem('user', JSON.stringify(newUser));
        localStorage.setItem('token', access);
        return true;
      }
      return false;
    } catch (e) {
      return false;
    }
  }

  const logout = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('user');
    localStorage.removeItem('token');
    router.push('/login');
  };

  return <AuthContext.Provider value={{ user, login, signup, logout }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
}

