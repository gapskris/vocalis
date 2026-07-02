'use client';
import { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { useRouter } from 'next/navigation';

interface User {
  id: number;
  email: string;
  name: string;
  role?: string;
  tenantName?: string;
  tenant_id?: string; // Phase 8: Required for component props
}

interface AuthContextType {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<{ success: boolean; error?: string }>;
  signup: (name: string, email: string, password: string, companyName: string) => Promise<{ success: boolean; error?: string }>;
  logout: () => void;
  updateTenantName: (newName: string) => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

// Use Next.js API proxy for all client-to-BFF communication to avoid CORS
const BFF_URL = '/api/proxy';

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    const stored = localStorage.getItem('user');
    const token = localStorage.getItem('access_token');
    
    if (stored) {
      setUser(JSON.parse(stored));
    }
    
    if (token) {
      refreshUserDetails(token);
    } else {
      setLoading(false);
    }
  }, []);

  const refreshUserDetails = async (token: string) => {
    try {
      console.log('[DEBUG][AuthContext] Refreshing user details from /api/auth/me...');
      const res = await fetch(`${BFF_URL}/api/auth/me`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (res.ok) {
        const data = await res.json();
        console.log('[DEBUG][AuthContext] User details refreshed:', data);
        const updatedUser = {
          id: data.user_id,
          email: data.email,
          name: data.name,
          role: data.role,
          tenantName: data.tenant_name,
          tenant_id: data.tenant_id
        };
        setUser(updatedUser);
        localStorage.setItem('user', JSON.stringify(updatedUser));
      } else if (res.status === 401) {
        console.warn('[DEBUG][AuthContext] Token expired during refresh. Logging out.');
        logout();
      }
    } catch (err) {
      console.error('[DEBUG][AuthContext] Failed to refresh user details:', err);
    } finally {
      setLoading(false);
    }
  };

  const login = async (email: string, password: string): Promise<{ success: boolean; error?: string }> => {
    console.log(`[DEBUG][login] Sending login request for ${email} to ${BFF_URL}/api/auth/login`);
    try {
      const res = await fetch(`${BFF_URL}/api/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
      });
      
      console.log(`[DEBUG][login] Response status: ${res.status} ${res.statusText}`);
      
      if (!res.ok) {
        let errorMessage = 'Invalid credentials';
        
        // Prioritize status-based messages
        if (res.status === 429) {
          errorMessage = 'Too many attempts. Please try again in 1 minute.';
        } else {
          try {
            // Clone the response because we might need it again or for statusText
            const resClone = res.clone();
            const errorData = await resClone.json();
            errorMessage = errorData.detail || errorData.error || errorMessage;
          } catch (e) {
            errorMessage = res.statusText || errorMessage;
          }
        }
        
        console.log(`[DEBUG][login] Login failed with status ${res.status}. Error: ${errorMessage}`);
        return { success: false, error: errorMessage };
      }
      
      const data = await res.json();
      console.log('[DEBUG][login] Login successful, received data:', { ...data, access_token: '***', refresh_token: '***' });
      // Decode JWT to extract role
      const decoded = JSON.parse(atob(data.access_token.split('.')[1]));
      const userRole = decoded.role || 'user';
      console.log(`[DEBUG][login] Decoded user role: ${userRole}`);

      const newUser = { 
        id: data.user_id,
        email, 
        name: data.user_name || email.split('@')[0],
        role: userRole,
        tenantName: data.tenant_name
      };
      setUser(newUser);
      
      // Store JWT tokens and user role
      localStorage.setItem('user', JSON.stringify(newUser));
      localStorage.setItem('access_token', data.access_token);
      localStorage.setItem('refresh_token', data.refresh_token);
      localStorage.setItem('user_role', userRole);
      
      return { success: true };
    } catch (err) {
      console.error('Login error:', err);
      return { success: false, error: 'Network error or server unreachable' };
    }
  };

  const signup = async (name: string, email: string, password: string, companyName: string): Promise<{ success: boolean; error?: string }> => {
    try {
      const res = await fetch(`${BFF_URL}/api/auth/signup`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, company_name: companyName, email, password })
      });
      
      if (!res.ok) {
        let errorMessage = 'Failed to create account';
        try {
          const errorData = await res.json();
          // Pydantic validation errors come back as { detail: [...] }
          if (Array.isArray(errorData.detail)) {
            errorMessage = errorData.detail.map((e: any) => e.msg).join('. ');
          } else if (errorData.detail) {
            errorMessage = errorData.detail;
          }
        } catch (_) {}
        return { success: false, error: errorMessage };
      }
      
      const data = await res.json();
      // Decode JWT to extract role
      const decoded = JSON.parse(atob(data.access_token.split('.')[1]));
      const userRole = decoded.role || 'user';

      const newUser = { 
        id: data.user_id,
        email, 
        name: data.user_name || name,
        role: userRole,
        tenantName: data.tenant_name
      };
      setUser(newUser);
      
      // Store JWT tokens and user role
      localStorage.setItem('user', JSON.stringify(newUser));
      localStorage.setItem('access_token', data.access_token);
      localStorage.setItem('refresh_token', data.refresh_token);
      localStorage.setItem('user_role', userRole);
      
      return { success: true };
    } catch (err) {
      console.error('Signup error:', err);
      return { success: false, error: 'Network error or server unreachable' };
    }
  };

  const logout = () => {
    setUser(null);
    localStorage.removeItem('user');
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('user_role');
    router.push('/login');
  };

  const updateTenantName = (newName: string) => {
    if (!user) return;
    const updatedUser = { ...user, tenantName: newName };
    setUser(updatedUser);
    localStorage.setItem('user', JSON.stringify(updatedUser));
  };

  return <AuthContext.Provider value={{ user, loading, login, signup, logout, updateTenantName }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
}

