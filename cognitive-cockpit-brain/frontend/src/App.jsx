import React from 'react';
import { useWebSocket } from './hooks/useWebSocket';
import { VideoPanel } from './components/VideoPanel';
import { RiskGauge } from './components/RiskGauge';
import { ReasoningPanel } from './components/ReasoningPanel';
import { ProfileCard } from './components/ProfileCard';
import { AlertModal } from './components/AlertModal';
import { NotificationTray } from './components/NotificationTray';
import { SystemHealthBadge } from './components/SystemHealthBadge';
import { Eye, ShieldAlert, Cpu } from 'lucide-react';

export default function App() {
  const { data, isConnected } = useWebSocket('ws://localhost:8000/ws');

  const defaultState = {
    profile: { name: 'Guest Driver', matched: false, temp_pref: 21, playlist: 'Stellantis Radio', driving_history_summary: 'Connecting telemetry stream...' },
    vision: { ear: 0.30, mar: 0.15, gaze_direction: 'road', eye_closure_duration_ms: 0, yawn_count_last_5min: 0 },
    scores: { attention_score: 100, fatigue_score: 0, distraction_score: 0, risk_level: 'LOW' },
    reasoning: 'Driver attentiveness nominal. Eye closure and gaze patterns within safety threshold.',
    recommendation: 'None — continue monitoring.',
    drowsy: false,
    distracted: false,
    active_alert: null,
    notifications: [],
    input_gated: false,
    occupant_left_behind: false,
    system_health: { fps: 15.0, performance_mode: false, modules_degraded: [] }
  };

  const state = data || defaultState;

  // Construct fallback alert object if backend active_alert isn't populated for occupant_left_behind
  const activeAlert = state.active_alert || (
    state.occupant_left_behind ? {
      id: 'occupant-left-behind-static',
      type: 'OCCUPANT_LEFT_BEHIND',
      title: 'OCCUPANT LEFT BEHIND ALERT',
      message: 'Occupant detected in vehicle after ignition turned OFF!',
      composite_score: 95.0,
      severity: 'CRITICAL',
      dismiss_duration_s: 15.0,
    } : null
  );

  return (
    <div className="min-h-screen bg-[#0B0E14] text-[#F5F7FA] p-4 flex flex-col justify-between max-w-[1500px] mx-auto relative">
      {/* Event-driven Alert Modal with 15s stable timer */}
      <AlertModal alert={activeAlert} />

      {/* Cockpit Header Banner */}
      <header className="bg-[#131826] border border-[#1F2937] rounded-xl px-4 py-2.5 flex items-center justify-between shadow-lg mb-3">
        <div className="flex items-center gap-3">
          <div className="bg-[#00D9FF]/10 text-[#00D9FF] p-2 rounded-lg border border-[#00D9FF]/30">
            <Cpu size={22} className="animate-pulse" />
          </div>
          <div>
            <h1 className="text-base font-bold tracking-wider text-[#00D9FF] uppercase">
              STELLANTIS <span className="text-[#F5F7FA]">COGNITIVE COCKPIT BRAIN</span>
            </h1>
            <p className="text-[10px] text-[#8A94A6]">REAL-TIME DRIVER MONITORING & EXPLAINABLE SAFETY HMI</p>
          </div>
        </div>

        <div className="flex items-center gap-3 text-xs font-semibold">
          <div className="flex items-center gap-2 bg-[#0B0E14] px-3 py-1.5 rounded-lg border border-[#1F2937]">
            <span className={`w-2 h-2 rounded-full ${isConnected ? 'bg-[#2ED47A] animate-pulse' : 'bg-[#FF3B4E]'}`}></span>
            <span className="text-[#8A94A6]">{isConnected ? 'WEBSOCKET ACTIVE' : 'RECONNECTING...'}</span>
          </div>
        </div>
      </header>

      {/* Top Section: Video Stream + Gauges */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-3 mb-1">
        <div className="lg:col-span-7">
          <VideoPanel streamUrl="http://localhost:8000/video_feed" />
        </div>
        <div className="lg:col-span-5 flex flex-col gap-3">
          <RiskGauge riskScore={100 - state.scores.attention_score} riskLevel={state.scores.risk_level} />
          <ProfileCard profile={state.profile} />
        </div>
      </div>

      {/* Hero AI Reasoning Panel */}
      <ReasoningPanel
        reasoning={state.reasoning}
        recommendation={state.recommendation}
        riskLevel={state.scores.risk_level}
      />

      {/* Bottom Telemetry Bar */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
        {/* Metric 1: Attention */}
        <div className="bg-[#131826] border border-[#1F2937] rounded-xl p-3 text-center shadow-lg">
          <div className="text-[10px] text-[#8A94A6] uppercase tracking-wider mb-1 flex items-center justify-center gap-1">
            <Eye size={12} className="text-[#00D9FF]" /> ATTENTION SCORE
          </div>
          <div className="text-2xl font-bold mono-number text-[#00D9FF]">
            {Math.round(state.scores.attention_score)}
          </div>
          <div className="text-[10px] text-[#8A94A6] mt-1 uppercase">
            GAZE: <b className="text-[#F5F7FA]">{state.vision.gaze_direction}</b>
          </div>
        </div>

        {/* Metric 2: Fatigue */}
        <div className="bg-[#131826] border border-[#1F2937] rounded-xl p-3 text-center shadow-lg">
          <div className="text-[10px] text-[#8A94A6] uppercase tracking-wider mb-1 flex items-center justify-center gap-1">
            <ShieldAlert size={12} className={state.vision.eye_closure_duration_ms > 400 ? "text-[#FF3B4E]" : "text-[#2ED47A]"} /> EYE CLOSURE (MS)
          </div>
          <div className={`text-2xl font-bold mono-number ${state.vision.eye_closure_duration_ms > 400 ? "text-[#FF3B4E]" : "text-[#2ED47A]"}`}>
            {Math.round(state.vision.eye_closure_duration_ms)}
          </div>
          <div className="text-[10px] text-[#8A94A6] mt-1">
            YAWNS (5M): <b className="text-[#F5F7FA]">{state.vision.yawn_count_last_5min}</b>
          </div>
        </div>

        {/* Metric 3: Notification Tray */}
        <NotificationTray notifications={state.notifications} inputGated={state.input_gated} />

        {/* Metric 4: System Health */}
        <SystemHealthBadge health={state.system_health} />
      </div>
    </div>
  );
}
