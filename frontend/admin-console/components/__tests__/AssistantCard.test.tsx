import React from 'react';
import { render, screen } from '@testing-library/react';
import AssistantCard from '../AssistantCard';
import { DesignSystemProvider } from '../../app/context/DesignSystemContext';

const renderWithDesignSystem = (props: any, mode: 'classic' | 'modern' = 'classic') => {
  localStorage.setItem('design-mode', mode);
  return render(
    <DesignSystemProvider>
      <AssistantCard {...props} />
    </DesignSystemProvider>
  );
};

describe('AssistantCard', () => {
  const defaultProps = {
    name: 'SupportBot',
    type: 'Chat',
    dataSources: 3,
  };

  beforeEach(() => {
    localStorage.clear();
  });

  it('renders assistant information', () => {
    renderWithDesignSystem(defaultProps);
    expect(screen.getByText('SupportBot')).toBeInTheDocument();
    expect(screen.getByText('Chat')).toBeInTheDocument();
    expect(screen.getByText(/Knowledge/i)).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();
  });

  it('displays different assistant types', () => {
    renderWithDesignSystem({ ...defaultProps, type: 'Voice' });
    expect(screen.getByText('Voice')).toBeInTheDocument();
  });

  it('shows correct data source count', () => {
    renderWithDesignSystem({ ...defaultProps, dataSources: 5 });
    expect(screen.getByText('5')).toBeInTheDocument();
  });

  it('has card-container styling', () => {
    const { container } = renderWithDesignSystem(defaultProps);
    const card = container.querySelector('.card-container');
    expect(card).toBeInTheDocument();
  });
});
