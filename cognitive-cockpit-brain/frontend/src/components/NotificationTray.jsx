import React from 'react';
import { Bell, ShieldAlert, CheckCircle2, Lock } from 'lucide-react';

export function NotificationTray({ notifications = [], inputGated = false }) {
  const heldCount = notifications.filter(n => n.held).length;

  return (
    <div className="bg-[#131826] border border-[#1F2937] rounded-xl p-3 shadow-lg h-full flex flex-col justify-between">
      <div className="flex items-center justify-between border-b border-[#1F2937] pb-2 mb-2">
        <div className="flex items-center gap-2 text-xs font-bold text-[#8A94A6] uppercase tracking-wider">
          <Bell size={14} className="text-[#00D9FF]" /> NOTIFICATION QUEUE
        </div>
        {heldCount > 0 ? (
          <span className="text-[10px] bg-[#FFB020]/20 text-[#FFB020] px-2 py-0.5 rounded-full font-bold border border-[#FFB020]/40">
            {heldCount} HELD
          </span>
        ) : (
          <span className="text-[10px] bg-[#2ED47A]/20 text-[#2ED47A] px-2 py-0.5 rounded-full font-bold border border-[#2ED47A]/40 flex items-center gap-1">
            <CheckCircle2 size={10} /> CLEAR
          </span>
        )}
      </div>

      {inputGated && (
        <div className="bg-[#FF3B4E]/10 border border-[#FF3B4E]/40 text-[#FF3B4E] text-[11px] p-2 rounded-lg mb-2 flex items-center gap-2">
          <Lock size={14} className="shrink-0 animate-bounce" />
          <span><b>INPUT GATED:</b> Voice/gesture commands locked while eyes off-road!</span>
        </div>
      )}

      <div className="space-y-1.5 overflow-y-auto max-h-24 pr-1">
        {notifications.length === 0 ? (
          <p className="text-[11px] text-[#8A94A6] italic text-center py-2">No active notifications</p>
        ) : (
          notifications.map((notif) => (
            <div
              key={notif.id}
              className={`p-2 rounded-lg text-xs flex items-center justify-between border ${
                notif.bypassed_hold
                  ? 'bg-[#FF3B4E]/15 border-[#FF3B4E] text-[#FF3B4E] font-semibold'
                  : notif.held
                  ? 'bg-[#FFB020]/10 border-[#FFB020]/40 text-[#FFB020] opacity-60'
                  : 'bg-[#1F2937]/50 border-[#1F2937] text-[#F5F7FA]'
              }`}
            >
              <div className="flex items-center gap-2 truncate">
                {notif.bypassed_hold ? (
                  <ShieldAlert size={14} className="shrink-0 text-[#FF3B4E]" />
                ) : (
                  <Bell size={12} className="shrink-0 opacity-70" />
                )}
                <span className="truncate">{notif.text}</span>
              </div>
              <span className="text-[9px] uppercase font-bold px-1.5 py-0.5 rounded shrink-0 ml-1">
                {notif.bypassed_hold ? 'BYPASSED' : (notif.held ? 'HELD' : 'DELIVERED')}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
