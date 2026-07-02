import React from 'react';
import { render, screen, fireEvent, act } from '@testing-library/react';
import MetricsGrid from '../MetricsGrid';
import { DesignSystemProvider } from '../../app/context/DesignSystemContext';

// Wrap with provider since MetricsGrid uses useDesignSystem
const renderWithDesignSystem = (mode: 'classic' | 'modern' = 'classic') => {
  // Override localStorage before rendering
  localStorage.setItem('design-mode', mode);
  return render(
    <DesignSystemProvider>
      <MetricsGrid
        activeAssistants={3}
        totalQueries={1200}
        activeConversations7d={48}
        totalDocuments={22}
        totalConversations={300}
        deflectionRate={78.5}
        avgSentiment={4.2}
        estimatedSavings={15000}
      />
    </DesignSystemProvider>
  );
};

describe('MetricsGrid', () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.removeAttribute('data-design-mode');
  });

  // ── Unit Tests ──────────────────────────────────────────────────────────────

  it('renders all metric card labels', () => {
    renderWithDesignSystem();
    expect(screen.getByText('Deflection Rate')).toBeInTheDocument();
    expect(screen.getByText('Total Bots')).toBeInTheDocument();
    expect(screen.getByText('Total Queries')).toBeInTheDocument();
    expect(screen.getByText('Est. Savings')).toBeInTheDocument();
  });

  it('displays correct numeric values from props', () => {
    renderWithDesignSystem();
    expect(screen.getByText('78.5%')).toBeInTheDocument(); // deflectionRate
    expect(screen.getByText('3')).toBeInTheDocument();     // activeBots
  });

  it('displays avgSentiment formatted correctly', () => {
    renderWithDesignSystem();
    expect(screen.getByText('4.2/5.0')).toBeInTheDocument();
  });

  it('renders with default values when props are omitted', () => {
    render(
      <DesignSystemProvider>
        <MetricsGrid />
      </DesignSystemProvider>
    );
    // Shouldn't throw — default props should all be 0
    expect(screen.getByText('0%')).toBeInTheDocument();
  });

  // ── Design Mode Tests ────────────────────────────────────────────────────────

  it('applies card-container styling in classic mode', () => {
    const { container } = renderWithDesignSystem('classic');
    const cards = container.querySelectorAll('.card-container');
    expect(cards.length).toBeGreaterThan(0);
  });

  it('applies modern background in modern mode', () => {
    const { container } = renderWithDesignSystem('modern');
    // Modern mode uses bg-[#ECF3FE] which is hardcoded in MetricsGrid.tsx
    const modernCard = container.querySelector('.card-container');
    expect(modernCard?.className).toContain('bg-[#ECF3FE]');
    expect(modernCard?.className).toContain('card-container');
  });

  // ── Snapshot Tests ──────────────────────────────────────────────────────────

  it('matches snapshot in classic mode', () => {
    const { container } = renderWithDesignSystem('classic');
    expect(container).toMatchSnapshot();
  });

  it('matches snapshot in modern mode', () => {
    const { container } = renderWithDesignSystem('modern');
    expect(container).toMatchSnapshot();
  });
});
