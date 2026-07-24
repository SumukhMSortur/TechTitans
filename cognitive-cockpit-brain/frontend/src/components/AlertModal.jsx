import React, { useState, useEffect } from 'react';
import { AlertTriangle, ShieldAlert, XCircle, Clock } from 'lucide-react';

export function severityFromScore(score) {
  const val = Number(score) || 0;
  if (val < 30) return 'LOW';
  if (val < 55) return 'MODERATE';
  if (val < 80) return 'HIGH';
  return 'CRITICAL';
}

export function AlertModal({ alert, onDismiss }) {
  const [dismissedId, setDismissedId] = useState(null);
  const [timeLeftMs, setTimeLeftMs] = useState(15000);

  const eventId = alert?.id;
  const compositeScore = alert?.composite_score ?? alert?.score ?? 0;
  const severity = alert?.severity || severityFromScore(compositeScore);
  const durationMs = (alert?.dismiss_duration_s || 15) * 1000;

  // Key timer STRICTLY off eventId to prevent per-frame re-renders from resetting the timer
  useEffect(() => {
    if (!eventId || eventId === dismissedId) return;

    setTimeLeftMs(durationMs);
    const startTime = Date.now();

    const interval = setInterval(() => {
      const elapsed = Date.now() - startTime;
      const remaining = Math.max(0, durationMs - elapsed);
      setTimeLeftMs(remaining);

      if (remaining <= 0) {
        clearInterval(interval);
        setDismissedId(eventId);
        if (onDismiss) onDismiss(eventId);
      }
    }, 100);

    return () => clearInterval(interval);
  }, [eventId, durationMs]);

  // Don't render if no alert, or if this eventId was dismissed
  if (!alert || !eventId || eventId === dismissedId) {
    return null;
  }

  const secondsRemaining = Math.ceil(timeLeftMs / 1000);
  const progressPercent = Math.min(100, Math.max(0, (timeLeftMs / durationMs) * 100));

  const handleManualDismiss = () => {
    setDismissedId(eventId);
    if (onDismiss) onDismiss(eventId);
  };

  const getSeverityColors = (sev) => {
    switch (sev) {
      case 'CRITICAL':
        return { border: 'border-[#FF3B4E]', bg: 'bg-[#FF3B4E]/20', text: 'text-[#FF3B4E]', badge: 'bg-[#FF3B4E]' };
      case 'HIGH':
        return { border: 'border-[#FF5E00]', bg: 'bg-[#FF5E00]/20', text: 'text-[#FF5E00]', badge: 'bg-[#FF5E00]' };
      case 'MODERATE':
        return { border: 'border-[#FFB800]', bg: 'bg-[#FFB800]/20', text: 'text-[#FFB800]', badge: 'bg-[#FFB800]' };
      default:
        return { border: 'border-[#00D9FF]', bg: 'bg-[#00D9FF]/20', text: 'text-[#00D9FF]', badge: 'bg-[#00D9FF]' };
    }
  };

  const colors = getSeverityColors(severity);

  return (
    <div className={`fixed inset-0 z-50 ${colors.bg} backdrop-blur-md flex flex-col items-center justify-center p-6 border-8 ${colors.border}`}>
      <div className={`bg-[#0B0E14] border-2 ${colors.border} rounded-2xl p-8 max-w-lg w-full text-center shadow-2xl relative overflow-hidden`}>
        {/* Progress bar timer */}
        <div
          className={`absolute top-0 left-0 h-1.5 ${colors.badge} transition-all duration-100 ease-linear`}
          style={{ width: `${progressPercent}%` }}
        />

        <div className="flex justify-between items-center mb-4">
          <span className="text-xs font-mono text-[#8A94A6] flex items-center gap-1">
            <Clock size={12} /> Auto-dismissing in {secondsRemaining}s
          </span>
          <button
            onClick={handleManualDismiss}
            className="text-[#8A94A6] hover:text-white transition-colors p-1"
            title="Dismiss Alarm"
          >
            <XCircle size={20} />
          </button>
        </div>

        <AlertTriangle size={60} className={`${colors.text} mx-auto mb-3 animate-bounce`} />

        <h1 className={`text-2xl font-black ${colors.text} tracking-wider uppercase mb-2`}>
          {alert.title || `${severity} ALARM`}
        </h1>

        <p className="text-sm text-[#F5F7FA] mb-6 leading-relaxed bg-[#131826] p-4 rounded-xl border border-[#1F2937]">
          {alert.message}
        </p>

        <div className="flex items-center justify-center gap-3">
          <div className={`inline-flex items-center gap-2 ${colors.badge} text-white px-5 py-2 rounded-full text-xs font-bold uppercase tracking-wider shadow-lg`}>
            <ShieldAlert size={16} /> {severity} SAFETY INTERVENTION
          </div>
          <button
            onClick={handleManualDismiss}
            className="bg-[#1F2937] hover:bg-[#374151] text-[#F5F7FA] px-4 py-2 rounded-full text-xs font-semibold transition-colors"
          >
            Dismiss
          </button>
        </div>
      </div>
    </div>
  );
}

export { AlertModal as AlarmOverlay };
