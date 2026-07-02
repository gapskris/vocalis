// Mock for DesignSystemContext used across all component tests
export const mockToggleDesignMode = jest.fn();
export const mockSetDesignMode = jest.fn();

let currentMode = 'classic';

export function setMockDesignMode(mode: 'classic' | 'modern') {
  currentMode = mode;
}

export const useDesignSystem = jest.fn(() => ({
  designMode: currentMode as 'classic' | 'modern',
  toggleDesignMode: mockToggleDesignMode,
  setDesignMode: mockSetDesignMode,
}));

export const DesignSystemProvider = ({ children }: { children: React.ReactNode }) => (
  <>{children}</>
);
