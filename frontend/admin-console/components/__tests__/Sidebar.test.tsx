import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import Sidebar from '../Sidebar';
import { DesignSystemProvider } from '../../app/context/DesignSystemContext';

// Mock Next.js Link and useRouter
jest.mock('next/link', () => ({
  __esModule: true,
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

jest.mock('next/navigation', () => ({
  useRouter: () => ({ push: jest.fn() }),
  usePathname: () => '/dashboard',
}));

// Mock the entire AuthContext module
jest.mock('../../app/context/AuthContext', () => ({
  useAuth: () => ({
    user: {
      id: 1,
      email: 'admin@example.com',
      role: 'admin',
      tenant_id: '1',
      name: 'Admin User',
    },
    loading: false,
    login: jest.fn(),
    signup: jest.fn(),
    logout: jest.fn(),
    updateTenantName: jest.fn(),
  }),
}));

const renderSidebar = (mode: 'classic' | 'modern' = 'classic') => {
  localStorage.setItem('design-mode', mode);
  return render(
    <DesignSystemProvider>
      <Sidebar />
    </DesignSystemProvider>
  );
};

describe('Sidebar', () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.removeAttribute('data-design-mode');
  });

  // ── Unit Tests ──────────────────────────────────────────────────────────────

  it('renders the Vocalis brand name', () => {
    renderSidebar();
    expect(screen.getByText('Vocalis & Voice')).toBeInTheDocument();
  });

  it('renders navigation links for admin user', () => {
    renderSidebar();
    expect(screen.getByText('Dashboard')).toBeInTheDocument();
    expect(screen.getByText('AI Assistants')).toBeInTheDocument();
    expect(screen.getByText('History')).toBeInTheDocument();
  });

  it('renders the design mode toggle button', () => {
    renderSidebar();
    // The toggle shows "Classic Mode" when in classic
    expect(screen.getByText('Classic Mode')).toBeInTheDocument();
  });

  // ── Event Handler Tests ────────────────────────────────────────────────────

  it('toggle button switches from Classic to Modern mode when clicked', () => {
    renderSidebar('classic');
    const toggleBtn = screen.getByText('Classic Mode').closest('button')!;
    expect(toggleBtn).toBeInTheDocument();

    fireEvent.click(toggleBtn);

    // After clicking, the button should now show "Modern Mode"
    expect(screen.getByText('Modern Mode')).toBeInTheDocument();
  });

  it('toggle button switches from Modern to Classic mode when clicked', () => {
    renderSidebar('modern');
    const toggleBtn = screen.getByText('Modern Mode').closest('button')!;

    fireEvent.click(toggleBtn);

    expect(screen.getByText('Classic Mode')).toBeInTheDocument();
  });

  it('persists mode to localStorage after toggle', () => {
    renderSidebar('classic');
    const toggleBtn = screen.getByText('Classic Mode').closest('button')!;
    fireEvent.click(toggleBtn);

    expect(localStorage.getItem('design-mode')).toBe('modern');
  });

  // ── Design Mode Styling Tests ─────────────────────────────────────────────

  it('applies dark bg in classic mode', () => {
    const { container } = renderSidebar('classic');
    const sidebar = container.firstChild as HTMLElement;
    expect(sidebar?.className).toContain('bg-slate-900');
  });

  it('applies white bg in modern mode', () => {
    const { container } = renderSidebar('modern');
    const sidebar = container.firstChild as HTMLElement;
    expect(sidebar?.className).toContain('bg-white');
  });

  // ── Snapshot Tests ──────────────────────────────────────────────────────────

  it('matches snapshot in classic mode', () => {
    const { container } = renderSidebar('classic');
    expect(container).toMatchSnapshot();
  });

  it('matches snapshot in modern mode', () => {
    const { container } = renderSidebar('modern');
    expect(container).toMatchSnapshot();
  });
});
