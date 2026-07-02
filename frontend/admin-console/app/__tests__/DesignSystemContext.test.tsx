import React from 'react';
import { render, screen, act } from '@testing-library/react';
import { renderHook } from '@testing-library/react';
import { DesignSystemProvider, useDesignSystem } from '../../app/context/DesignSystemContext';

// Helper wrapper
const wrapper = ({ children }: { children: React.ReactNode }) => (
  <DesignSystemProvider>{children}</DesignSystemProvider>
);

describe('DesignSystemContext', () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.removeAttribute('data-design-mode');
  });

  it('defaults to "classic" mode when no saved preference', () => {
    const { result } = renderHook(() => useDesignSystem(), { wrapper });
    expect(result.current.designMode).toBe('classic');
  });

  it('loads saved mode from localStorage on mount', async () => {
    localStorage.setItem('design-mode', 'modern');
    const { result } = renderHook(() => useDesignSystem(), { wrapper });
    // Should eventually load the modern style
    await act(async () => {
      expect(result.current.designMode).toBe('modern');
    });
  });

  it('toggleDesignMode switches from classic to modern', () => {
    const { result } = renderHook(() => useDesignSystem(), { wrapper });
    expect(result.current.designMode).toBe('classic');

    act(() => {
      result.current.toggleDesignMode();
    });

    expect(result.current.designMode).toBe('modern');
  });

  it('toggleDesignMode switches from modern back to classic', () => {
    const { result } = renderHook(() => useDesignSystem(), { wrapper });

    act(() => {
      result.current.setDesignMode('modern');
    });
    expect(result.current.designMode).toBe('modern');

    act(() => {
      result.current.toggleDesignMode();
    });
    expect(result.current.designMode).toBe('classic');
  });

  it('setDesignMode persists to localStorage', () => {
    const { result } = renderHook(() => useDesignSystem(), { wrapper });

    act(() => {
      result.current.setDesignMode('modern');
    });

    expect(localStorage.getItem('design-mode')).toBe('modern');
  });

  it('setDesignMode updates data-design-mode attribute on documentElement', () => {
    const { result } = renderHook(() => useDesignSystem(), { wrapper });

    act(() => {
      result.current.setDesignMode('modern');
    });

    expect(document.documentElement.getAttribute('data-design-mode')).toBe('modern');
  });

  it('setDesignMode updates back to classic', () => {
    const { result } = renderHook(() => useDesignSystem(), { wrapper });

    act(() => {
      result.current.setDesignMode('modern');
      result.current.setDesignMode('classic');
    });

    expect(result.current.designMode).toBe('classic');
    expect(localStorage.getItem('design-mode')).toBe('classic');
  });

  it('throws an error when used outside of DesignSystemProvider', () => {
    // Suppress the console error that React displays
    const spy = jest.spyOn(console, 'error').mockImplementation(() => {});
    expect(() => renderHook(() => useDesignSystem())).toThrow(
      'useDesignSystem must be used within a DesignSystemProvider'
    );
    spy.mockRestore();
  });
});
