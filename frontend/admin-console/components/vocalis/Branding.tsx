"use client";
import React from 'react';

export const VocalisLogo = ({ size = 40, className = "" }: { size?: number, className?: string }) => {
  return (
    <div className={`relative flex items-center justify-center ${className}`} style={{ width: size, height: size }}>
      <svg 
        viewBox="0 0 100 100" 
        fill="none" 
        xmlns="http://www.w3.org/2000/svg"
        className="w-full h-full drop-shadow-[0_0_12px_rgba(59,130,246,0.8)]"
      >
        {/* Main 'V' Shape */}
        <path 
          d="M20 25 L50 85 L80 25" 
          stroke="#3b82f6" 
          strokeWidth="6" 
          strokeLinecap="round" 
          strokeLinejoin="round"
          className="animate-pulse"
        />
        <path 
          d="M20 25 L50 85 L80 25" 
          stroke="#93c5fd" 
          strokeWidth="1.5" 
          strokeLinecap="round" 
          strokeLinejoin="round"
          opacity="0.8"
        />
        
        {/* Heartbeat/Wave Path */}
        <path 
          d="M10 55 H30 L38 45 L45 65 L55 35 L62 55 L70 55 H90" 
          stroke="#3b82f6" 
          strokeWidth="4" 
          strokeLinecap="round" 
          strokeLinejoin="round"
          className="glow-path"
        />
        <path 
          d="M10 55 H30 L38 45 L45 65 L55 35 L62 55 L70 55 H90" 
          stroke="#ffffff" 
          strokeWidth="1" 
          strokeLinecap="round" 
          strokeLinejoin="round"
          opacity="0.9"
        />
      </svg>
      
      <style jsx>{`
        .glow-path {
          stroke-dasharray: 200;
          stroke-dashoffset: 200;
          animation: wave-pulse 3s infinite linear;
          filter: drop-shadow(0 0 5px #3b82f6);
        }
        @keyframes wave-pulse {
          0% { stroke-dashoffset: 200; opacity: 0.3; }
          50% { stroke-dashoffset: 100; opacity: 1; }
          100% { stroke-dashoffset: 0; opacity: 0.3; }
        }
      `}</style>
    </div>
  );
};

export const InstitutionalSeal = () => {
  return (
    <div className="flex items-center gap-3 group px-1">
      <VocalisLogo size={44} />
      <div>
        <h1 className="text-2xl font-black tracking-tighter text-white uppercase leading-none group-hover:text-blue-400 transition-colors">
          Vocalis
        </h1>
        <p className="text-[9px] font-black uppercase tracking-[0.4em] text-blue-400 leading-none mt-1">
          Institutional AI
        </p>
      </div>
    </div>
  );
};
