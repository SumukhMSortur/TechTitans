import React from 'react';
import { Activity, AlertCircle } from 'lucide-react';

export function SystemHealthBadge({ health = {} }) {
  const { fps = 15.0, performance_mode = false, modules_degraded = [] } = health;

  return (
    <div className="bg-[#131826] border border-[#1F2937] rounded-xl p-3 shadow-lg flex flex-col justify-between h-full">
      <div className="flex items-center justify-between border-b border-[#1F2937] pb-2 mb-1">
        <div className="flex items-center gap-2 text-xs font-bold text-[#8A94A6] uppercase tracking-wider">
          <Activity size={14} className="text-[#00D9FF]" /> SYSTEM HEALTH
        </div>
        <div className="text-xs font-bold mono-number text-[#F5F7FA]">
          {fps} <span className="text-[10px] text-[#8A94A6]">FPS</span>
        </div>
      </div>

      <div className="flex items-center justify-between text-xs mt-1">
        <span className="text-[#8A94A6]">PERFORMANCE MODE:</span>
        {performance_mode ? (
          <span className="text-[#FFB020] font-bold text-[10px] uppercase bg-[#FFB020]/15 px-2 py-0.5 rounded border border-[#FFB020]/40">
            ACTIVE (CADENCE WIDENED)
          </span>
        ) : (
          <span className="text-[#2ED47A] font-bold text-[10px] uppercase bg-[#2ED47A]/15 px-2 py-0.5 rounded border border-[#2ED47A]/40">
            NOMINAL (15 FPS)
          </span>
        )}
      </div>

      {modules_degraded.length > 0 && (
        <div className="mt-1 flex items-center gap-1 text-[10px] text-[#FFB020]">
          <AlertCircle size={10} />
          <span>Degraded: {modules_degraded.join(', ')}</span>
        </div>
      )}
    </div>
  );
}
