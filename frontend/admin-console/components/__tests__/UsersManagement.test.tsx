import React from 'react';
import { render, screen } from '@testing-library/react';
import UsersManagement from '../super-admin/UsersManagement';
import { DesignSystemProvider } from '../../app/context/DesignSystemContext';
import { ToastProvider } from '../../app/context/ToastContext';

// Mock fetch for API calls
global.fetch = jest.fn();

const mockUsers = [
  {
    id: 1,
    tenant_id: 1,
    tenant_name: 'Acme Corp',
    name: 'Alice Admin',
    email: 'alice@acme.com',
    role: 'ADMIN',
    is_active: true,
    created_at: '2024-01-01T00:00:00Z'
  },
  {
    id: 2,
    tenant_id: 2,
    tenant_name: 'Globex',
    name: 'Bob User',
    email: 'bob@globex.com',
    role: 'USER',
    is_active: false,
    created_at: '2024-02-01T00:00:00Z'
  }
];

const renderWithDesignSystem = (mode: 'classic' | 'modern' = 'classic') => {
  localStorage.setItem('design-mode', mode);
  return render(
    <DesignSystemProvider>
      <ToastProvider>
        <UsersManagement token="test-token" />
      </ToastProvider>
    </DesignSystemProvider>
  );
};

describe('UsersManagement', () => {
  beforeEach(() => {
    localStorage.clear();
    jest.clearAllMocks();
    (global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => mockUsers
    });
  });

  it('renders loading state initially', () => {
    renderWithDesignSystem();
    expect(screen.getByText(/Scanning platform directories/i)).toBeInTheDocument();
  });

  it('renders user table after loading', async () => {
    renderWithDesignSystem();
    expect(await screen.findByText('Alice Admin')).toBeInTheDocument();
    expect(screen.getByText('bob@globex.com')).toBeInTheDocument();
  });

  it('matches snapshot in classic mode', async () => {
    const { container } = renderWithDesignSystem('classic');
    await screen.findByText('Alice Admin');
    expect(container).toMatchSnapshot();
  });

  it('matches snapshot in modern mode', async () => {
    const { container } = renderWithDesignSystem('modern');
    await screen.findByText('Alice Admin');
    expect(container).toMatchSnapshot();
  });
});
