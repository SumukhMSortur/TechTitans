import React from 'react';
import { AlertTriangle, ShieldAlert } from 'lucide-react';

export function AlarmOverlay({ active = false, title = 'CRITICAL DROWSINESS DETECTED', message = '' }) {
  if (!active) return null;

  return (
    <div className="fixed inset-0 z-50 bg-[#FF3B4E]/30 backdrop-blur-md flex flex-col items-center justify-center p-6 border-8 border-[#FF3B4E] animate-pulse">
      <div className="bg-[#0B0E14] border-2 border-[#FF3B4E] rounded-2xl p-8 max-w-lg text-center shadow-2xl">
        <AlertTriangle size={64} className="text-[#FF3B4E] mx-auto mb-4 animate-bounce" />
        <h1 className="text-2xl font-black text-[#FF3B4E] tracking-wider uppercase mb-2">
          {title}
        </h1>
        <p className="text-sm text-[#F5F7FA] mb-6 leading-relaxed">
          {message || 'Driver attentiveness compromised. Please focus on the road immediately.'}
        </p>
        <div className="inline-flex items-center gap-2 bg-[#FF3B4E] text-white px-6 py-2 rounded-full text-xs font-bold uppercase tracking-wider shadow-lg">
          <ShieldAlert size={16} /> EMERGENCY SAFETY INTERVENTION ACTIVE
        </div>
      </div>
    </div>
  );
}
