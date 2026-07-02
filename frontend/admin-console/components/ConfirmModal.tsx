'use client';
import { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import { useDesignSystem } from '../app/context/DesignSystemContext';
import { AlertTriangle } from 'lucide-react';

interface ConfirmModalProps {
  isOpen: boolean;
  title: string;
  message: React.ReactNode;
  confirmLabel?: string;
  cancelLabel?: string;
  variant?: 'danger' | 'warning';
  onConfirm: () => void;
  onCancel: () => void;
}

export default function ConfirmModal({
  isOpen,
  title,
  message,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  variant = 'danger',
  onConfirm,
  onCancel,
}: ConfirmModalProps) {
  const { theme } = useDesignSystem();
  const [isMounted, setIsMounted] = useState(false);
  useEffect(() => { setIsMounted(true); }, []);

  if (!isMounted || !isOpen) return null;

  const confirmBtnCls = variant === 'danger'
    ? 'bg-red-500 hover:bg-red-600 shadow-red-500/20'
    : 'bg-amber-500 hover:bg-amber-600 shadow-amber-500/20';

  return createPortal(
    <div
      className="fixed inset-0 z-[200] flex items-center justify-center bg-black/50 backdrop-blur-sm animate-in fade-in duration-200"
      onClick={onCancel}
    >
      <div
        className={`w-full max-w-md mx-4 p-6 rounded-2xl shadow-2xl animate-in fade-in zoom-in-95 duration-200 ${
          theme === 'dark'
            ? 'bg-slate-900 border border-white/10 text-white glass-panel'
            : 'bg-white border border-slate-200 text-slate-900'
        }`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start gap-4 mb-4">
          <div className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${variant === 'danger' ? 'bg-red-50 text-red-500' : 'bg-amber-50 text-amber-500'}`}>
            <AlertTriangle size={20} />
          </div>
          <div>
            <h3 className="text-lg font-bold leading-tight">{title}</h3>
            <p className={`mt-1 text-sm leading-relaxed ${theme === 'dark' ? 'text-slate-400' : 'text-slate-600'}`}>
              {message}
            </p>
          </div>
        </div>

        <div className="flex justify-end gap-3 mt-6">
          <button
            onClick={onCancel}
            className={`px-4 py-2 text-sm font-bold rounded-xl transition-colors ${
              theme === 'dark'
                ? 'text-slate-300 bg-white/5 hover:bg-white/10'
                : 'text-slate-600 bg-slate-100 hover:bg-slate-200'
            }`}
          >
            {cancelLabel}
          </button>
          <button
            onClick={onConfirm}
            className={`px-4 py-2 text-sm font-bold text-white rounded-xl shadow-lg transition-all ${confirmBtnCls}`}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>,
    document.body
  );
}
