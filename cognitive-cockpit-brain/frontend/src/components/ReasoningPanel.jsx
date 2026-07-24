import React from 'react';
import { Brain, Zap } from 'lucide-react';

export function ReasoningPanel({ reasoning = '', recommendation = '', riskLevel = 'LOW' }) {
  const getBadgeStyle = (level) => {
    switch (level) {
      case 'CRITICAL':
      case 'HIGH':
        return 'bg-[#FF3B4E]/15 text-[#FF3B4E] border-[#FF3B4E]';
      case 'MODERATE':
        return 'bg-[#FFB020]/15 text-[#FFB020] border-[#FFB020]';
      default:
        return 'bg-[#2ED47A]/15 text-[#2ED47A] border-[#2ED47A]';
    }
  };

  return (
    <div className="bg-gradient-to-r from-[#131826] to-[#1A2235] border border-[#2A364F] border-l-4 border-l-[#00D9FF] rounded-xl p-4 shadow-xl my-3">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2 text-[#00D9FF] text-xs font-bold tracking-wider uppercase">
          <Brain size={18} className="animate-pulse" /> COGNITIVE REASONING ENGINE (EXPLAINABLE AI)
        </div>
        <span className={`text-xs font-bold px-3 py-1 rounded-full border ${getBadgeStyle(riskLevel)}`}>
          STATE: {riskLevel}
        </span>
      </div>

      <p className="text-[#F5F7FA] text-base leading-relaxed font-normal mb-2 italic">
        "{reasoning || 'Driver state nominal. All physical and emotional signals within threshold.'}"
      </p>

      {recommendation && (
        <div className="flex items-center gap-2 text-xs font-semibold text-[#FFB020] bg-[#FFB020]/10 p-2 rounded-lg border border-[#FFB020]/30">
          <Zap size={14} className="shrink-0" />
          <span>SYSTEM RECOMMENDATION: {recommendation}</span>
        </div>
      )}
    </div>
  );
}
