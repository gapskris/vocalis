'use client';
import React, { useState, useRef } from 'react';
import { useDesignSystem } from '../app/context/DesignSystemContext';

interface EnterpriseTooltipProps {
  children: React.ReactNode;
  title: string;
  enterpriseContext: string;
  customerContext: string;
  position?: 'top' | 'bottom' | 'left' | 'right';
  className?: string;
}

export default function EnterpriseTooltip({
  children,
  title,
  enterpriseContext,
  customerContext,
  position = 'top',
  className = ''
}: EnterpriseTooltipProps) {
  const [isVisible, setIsVisible] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const { designMode } = useDesignSystem();

  const getPositionClasses = () => {
    switch (position) {
      case 'top':
        return 'bottom-full left-1/2 -translate-x-1/2 mb-3';
      case 'bottom':
        return 'top-full left-1/2 -translate-x-1/2 mt-3';
      case 'left':
        return 'right-full top-1/2 -translate-y-1/2 mr-3';
      case 'right':
        return 'left-full top-1/2 -translate-y-1/2 ml-3';
      default:
        return 'bottom-full left-1/2 -translate-x-1/2 mb-3';
    }
  };

  const tooltipBg   = designMode === 'modern' ? 'bg-white border-slate-200 shadow-xl' : 'bg-slate-900 border-white/10 shadow-2xl';
  const titleText   = 'text-header-sub text-sm';
  const bodyText    = 'text-body-muted text-xs';
  const subText     = 'text-body-muted text-xs italic opacity-80';
  const divider     = designMode === 'modern' ? 'border-slate-100' : 'border-white/5';
  const arrowBg     = designMode === 'modern' ? 'bg-white border-slate-200' : 'bg-slate-900 border-white/10';

  return (
    <div 
      className={`relative inline-block ${className}`}
      onMouseEnter={() => setIsVisible(true)}
      onMouseLeave={() => setIsVisible(false)}
      ref={containerRef}
    >
      {children}
      
      {isVisible && (
        <div className={`absolute z-[100] w-64 p-4 rounded-2xl backdrop-blur-xl border animate-in fade-in zoom-in-95 duration-200 ${tooltipBg} ${getPositionClasses()}`}>
          <div className="flex items-center gap-2 mb-3">
            <div className="w-7 h-7 rounded-lg bg-blue-600 flex items-center justify-center text-[10px] font-bold text-white shadow-md shadow-blue-500/20">
              IQ
            </div>
            <h5 className={titleText}>{title}</h5>
          </div>
          
          <div className="space-y-3">
            <div className="space-y-1">
              <span className="text-label-caps text-blue-500 block mb-1">
                Enterprise Value
              </span>
              <p className={bodyText}>
                {enterpriseContext}
              </p>
            </div>
            
            <div className={`space-y-1 pt-2 border-t ${divider}`}>
              <span className="text-label-caps text-emerald-500 block mb-1">
                Customer Impact
              </span>
              <p className={subText}>
                {customerContext}
              </p>
            </div>
          </div>
          
          {/* Arrow */}
          <div className={`absolute w-3 h-3 rotate-45 border ${arrowBg} ${
            position === 'top' ? 'bottom-[-6px] left-1/2 -translate-x-1/2 border-r border-b' :
            position === 'bottom' ? 'top-[-6px] left-1/2 -translate-x-1/2 border-l border-t' :
            position === 'left' ? 'right-[-6px] top-1/2 -translate-y-1/2 border-r border-t' :
            'left-[-6px] top-1/2 -translate-y-1/2 border-l border-b'
          }`} />
        </div>
      )}
    </div>
  );
}
