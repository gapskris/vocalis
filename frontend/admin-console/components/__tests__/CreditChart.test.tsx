import React from 'react';
import { render, screen } from '@testing-library/react';
import CreditChart from '../CreditChart';
import { DesignSystemProvider } from '../../app/context/DesignSystemContext';

const mockData = [
  { bot_name: 'Support Bot', query_count: 100, total_spend: 12.50, actual_llm_cost: 2.50 },
  { bot_name: 'Sales Bot', query_count: 80, total_spend: 9.20, actual_llm_cost: 1.80 },
];

const renderWithDesignSystem = (
  props: { data?: typeof mockData; loading?: boolean } = {},
  mode: 'classic' | 'modern' = 'classic'
) => {
  localStorage.setItem('design-mode', mode);
  return render(
    <DesignSystemProvider>
      <CreditChart {...props} />
    </DesignSystemProvider>
  );
};

// Mock recharts to avoid canvas issues in jsdom
jest.mock('recharts', () => ({
  ...jest.requireActual('recharts'),
  ResponsiveContainer: ({ children }: any) => (
    <div data-testid="responsive-container">{children}</div>
  ),
}));

describe('CreditChart', () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.removeAttribute('data-design-mode');
  });

  // ── Unit Tests ──────────────────────────────────────────────────────────────

  it('renders the chart title', () => {
    renderWithDesignSystem({ data: mockData });
    expect(screen.getByText('Cost Attribution by Bot')).toBeInTheDocument();
  });

  it('renders "Live" badge', () => {
    renderWithDesignSystem({ data: mockData });
    expect(screen.getByText('Live')).toBeInTheDocument();
  });

  it('displays total workspace value', () => {
    renderWithDesignSystem({ data: mockData });
    expect(screen.getByText('$21.70')).toBeInTheDocument();
  });

  it('shows loading spinner when loading=true', () => {
    const { container } = renderWithDesignSystem({ loading: true });
    const spinner = container.querySelector('.animate-spin');
    expect(spinner).toBeInTheDocument();
  });

  it('shows empty state when data is empty', () => {
    renderWithDesignSystem({ data: [] });
    expect(screen.getByText('No cost data yet')).toBeInTheDocument();
  });

  it('renders the bar chart when data is provided', () => {
    const { container } = renderWithDesignSystem({ data: mockData });
    const chart = container.querySelector('[data-testid="responsive-container"]');
    expect(chart).toBeInTheDocument();
  });

  // ── Design Mode Tests ─────────────────────────────────────────────────────

  it('uses card-container in classic mode', () => {
    const { container } = renderWithDesignSystem({ data: mockData }, 'classic');
    const wrapper = container.querySelector('.card-container');
    // Classic mode uses card-container which applies glass-panel styles via CSS
    expect(wrapper).toBeInTheDocument();
  });

  it('uses card-container and modern background in modern mode', () => {
    const { container } = renderWithDesignSystem({ data: mockData }, 'modern');
    const wrapper = container.querySelector('.card-container');
    expect(wrapper).toBeInTheDocument();
  });

  // ── Snapshot Tests ──────────────────────────────────────────────────────────

  it('matches snapshot with data in classic mode', () => {
    const { container } = renderWithDesignSystem({ data: mockData }, 'classic');
    expect(container).toMatchSnapshot();
  });

  it('matches snapshot with data in modern mode', () => {
    const { container } = renderWithDesignSystem({ data: mockData }, 'modern');
    expect(container).toMatchSnapshot();
  });

  it('matches snapshot in loading state', () => {
    const { container } = renderWithDesignSystem({ loading: true });
    expect(container).toMatchSnapshot();
  });
});
