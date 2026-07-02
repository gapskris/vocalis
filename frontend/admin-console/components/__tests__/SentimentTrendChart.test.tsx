import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import SentimentTrendChart from '../SentimentTrendChart';
import { DesignSystemProvider } from '../../app/context/DesignSystemContext';

const mockData = [
  { date: '2024-01-01', Satisfied: 50, Neutral: 30, Frustrated: 20 },
  { date: '2024-01-02', Satisfied: 60, Neutral: 25, Frustrated: 15 },
  { date: '2024-01-03', Satisfied: 45, Neutral: 35, Frustrated: 20 },
];

// Mock recharts to prevent canvas errors in jsdom
jest.mock('recharts', () => ({
  ...jest.requireActual('recharts'),
  ResponsiveContainer: ({ children }: any) => (
    <div data-testid="responsive-container">{children}</div>
  ),
  AreaChart: ({ children }: any) => <div data-testid="area-chart">{children}</div>,
  Area: () => null,
  XAxis: () => null,
  YAxis: () => null,
  CartesianGrid: () => null,
  Tooltip: () => null,
  Legend: () => null,
}));

const renderWithDesignSystem = (
  props: { data?: typeof mockData; loading?: boolean } = {},
  mode: 'classic' | 'modern' = 'classic'
) => {
  localStorage.setItem('design-mode', mode);
  const data = props.data !== undefined ? props.data : mockData; // default to mockData
  return render(
    <DesignSystemProvider>
      <SentimentTrendChart data={data} loading={props.loading} />
    </DesignSystemProvider>
  );
};

describe('SentimentTrendChart', () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.removeAttribute('data-design-mode');
  });

  // ── Unit Tests ──────────────────────────────────────────────────────────────

  it('renders chart title', () => {
    renderWithDesignSystem({ data: mockData });
    expect(screen.getByText('Sentiment Over Time')).toBeInTheDocument();
  });

  it('renders chart description', () => {
    renderWithDesignSystem({ data: mockData });
    expect(
      screen.getByText('Daily volume of Satisfied, Neutral, and Frustrated conversations.')
    ).toBeInTheDocument();
  });

  it('shows loading spinner when loading=true', () => {
    const { container } = renderWithDesignSystem({ loading: true });
    const spinner = container.querySelector('.animate-spin');
    expect(spinner).toBeInTheDocument();
  });

  it('shows empty state message when data is empty', () => {
    renderWithDesignSystem({ data: [] });
    expect(screen.getByText('No sentiment data available for this period.')).toBeInTheDocument();
  });

  it('renders the AreaChart when data is provided', () => {
    const { container } = renderWithDesignSystem({ data: mockData });
    expect(container.querySelector('[data-testid="area-chart"]')).toBeInTheDocument();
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

  it('matches snapshot in empty state', () => {
    const { container } = renderWithDesignSystem({ data: [] });
    expect(container).toMatchSnapshot();
  });
});
