import React from 'react';
import { UserCheck, Music, Thermometer, History } from 'lucide-react';

export function ProfileCard({ profile = {} }) {
  const {
    name = 'Guest Driver',
    matched = false,
    temp_pref = 21.0,
    playlist = 'Stellantis FM',
    driving_history_summary = 'Guest session active'
  } = profile;

  return (
    <div className="bg-[#131826] border border-[#1F2937] rounded-xl p-3 shadow-lg flex flex-col justify-between">
      <div className="flex items-center justify-between border-b border-[#1F2937] pb-2 mb-2">
        <div className="flex items-center gap-2">
          <UserCheck size={16} className={matched ? "text-[#00D9FF]" : "text-[#8A94A6]"} />
          <div>
            <div className="text-[10px] text-[#8A94A6] uppercase tracking-wider">BIOMETRIC DRIVER</div>
            <div className="text-sm font-bold text-[#00D9FF]">{name}</div>
          </div>
        </div>
        <div className="text-right">
          <div className="text-[10px] text-[#8A94A6] uppercase">CLIMATE PREF</div>
          <div className="text-xs font-bold mono-number text-[#F5F7FA] flex items-center gap-1 justify-end">
            <Thermometer size={12} className="text-[#FFB020]" /> {temp_pref}°C
          </div>
        </div>
      </div>

      <div className="bg-[#00D9FF]/5 p-2 rounded-lg border border-[#00D9FF]/20 text-xs mb-2 flex items-center gap-2 text-[#F5F7FA]">
        <Music size={14} className="text-[#00D9FF] shrink-0" />
        <span className="truncate"><b>Media:</b> {playlist}</span>
      </div>

      <div>
        <div className="text-[10px] text-[#8A94A6] font-semibold uppercase flex items-center gap-1 mb-1">
          <History size={10} /> DRIVING HISTORY SUMMARY
        </div>
        <p className="text-[11px] text-[#8A94A6] leading-tight">
          {driving_history_summary}
        </p>
      </div>
    </div>
  );
}
