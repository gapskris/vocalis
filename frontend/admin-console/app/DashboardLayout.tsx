'use client';
import { usePathname, useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { useAuth } from './context/AuthContext';
import { useDesignSystem } from './context/DesignSystemContext';
import Sidebar from '../components/Sidebar';
import TopBar from '../components/TopBar';

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading } = useAuth();
  const { designMode } = useDesignSystem();
  
  const isAuthPage = pathname === '/login' || pathname === '/signup';
  const isLandingPage = pathname === '/';
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);

  // Auto-close sidebar on route change
  useEffect(() => {
    setIsSidebarOpen(false);
  }, [pathname]);

  // Only protect dashboard and private routes, not landing or auth pages
  useEffect(() => {
    if (loading) return;
    if (!isAuthPage && !isLandingPage && !user) {
      router.push('/login');
    }
  }, [user, isAuthPage, isLandingPage, router, loading]);

  if (loading && !user) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-[#02040a]">
        <div className="w-12 h-12 border-4 border-blue-500/20 border-t-blue-500 rounded-full animate-spin"></div>
      </div>
    );
  }
  if (isAuthPage || isLandingPage) {
    return <>{children}</>;
  }
  if (!user) {
    return null;
  }

  return (
    <div className="flex h-screen overflow-hidden bg-[#02040a] dark">
      <Sidebar isOpen={isSidebarOpen} setIsOpen={setIsSidebarOpen} />
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <TopBar onMenuClick={() => setIsSidebarOpen(true)} />
        <main className="flex-1 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
}

