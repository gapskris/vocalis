import React from 'react';
import { render, screen } from '@testing-library/react';
import TenantMetrics from '../super-admin/TenantMetrics';
import { DesignSystemProvider } from '../../app/context/DesignSystemContext';

// Mock fetch for API calls
global.fetch = jest.fn();

const mockTenants = {
  tenants: [
    {
      id: 1,
      name: 'Acme Corp',
      user_count: 5,
      bot_count: 2,
      conversation_count: 150,
      created_at: '2024-01-01T00:00:00Z',
      daily_limit: 100
    },
    {
      id: 2,
      name: 'Globex',
      user_count: 3,
      bot_count: 1,
      conversation_count: 45,
      created_at: '2024-01-15T00:00:00Z',
      daily_limit: null
    }
  ],
  total: 2,
  skip: 0,
  limit: 50
};

const renderWithDesignSystem = (mode: 'classic' | 'modern' = 'classic') => {
  localStorage.setItem('design-mode', mode);
  return render(
    <DesignSystemProvider>
      <TenantMetrics token="test-token" />
    </DesignSystemProvider>
  );
};

describe('TenantMetrics', () => {
  beforeEach(() => {
    localStorage.clear();
    jest.clearAllMocks();
    (global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => mockTenants
    });
  });

  it('renders loading state initially', () => {
    renderWithDesignSystem();
    expect(screen.getByText(/Retrieving tenant intelligence/i)).toBeInTheDocument();
  });

  it('renders tenant table after loading', async () => {
    renderWithDesignSystem();
    expect(await screen.findByText('Acme Corp')).toBeInTheDocument();
    expect(screen.getByText('Globex')).toBeInTheDocument();
  });

  it('matches snapshot in classic mode', async () => {
    const { container } = renderWithDesignSystem('classic');
    await screen.findByText('Acme Corp');
    expect(container).toMatchSnapshot();
  });

  it('matches snapshot in modern mode', async () => {
    const { container } = renderWithDesignSystem('modern');
    await screen.findByText('Acme Corp');
    expect(container).toMatchSnapshot();
  });
});
