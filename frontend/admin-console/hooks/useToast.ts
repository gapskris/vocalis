"use client";

import { useToast as useToastContext } from "../app/context/ToastContext";

/**
 * Convenience hook for showing toasts
 */
export function useToast() {
  const { showToast } = useToastContext();
  
  return {
    success: (msg: string) => showToast(msg, "success"),
    error: (msg: string) => showToast(msg, "error"),
    info: (msg: string) => showToast(msg, "info"),
    warning: (msg: string) => showToast(msg, "warning"),
  };
}
