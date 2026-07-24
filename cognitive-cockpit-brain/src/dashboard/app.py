"""Cognitive Cockpit Brain — Main Streamlit Automotive HMI Dashboard.

Stellantis Smart Cockpit Challenge Prototype Entrypoint.
Renders live camera feed, animated Plotly risk indicator gauge, hero AI Reasoning Panel,
driver profile card, metric telemetry readouts, and notification queue state.
"""

import sys
import time
from pathlib import Path
import streamlit as st

# Add project root directory to python path
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from config.settings import UI_THEME
from src.dashboard.components.notification_feed import render_notification_feed
from src.dashboard.components.profile_card import render_profile_card
from src.dashboard.components.reasoning_panel import render_reasoning_panel
from src.dashboard.components.risk_gauge import render_risk_gauge
from src.dashboard.components.video_panel import render_video_panel
from src.dashboard.theme import get_custom_css
from src.pipeline.orchestrator import PipelineOrchestrator

# Streamlit Page Setup (16:9 widescreen layout)
st.set_page_config(
    page_title="Stellantis Cognitive Cockpit Brain",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Apply Automotive HMI Dark Cockpit CSS Theme
st.markdown(get_custom_css(), unsafe_allow_html=True)


@st.cache_resource
def get_orchestrator():
    """Initialize singleton pipeline orchestrator instance."""
    orchestrator = PipelineOrchestrator().start()
    return orchestrator


def main():
    """Main dashboard render and auto-refresh loop."""
    orchestrator = get_orchestrator()

    # Cockpit Header Banner
    st.markdown(
        f"""
        <div style="display: flex; justify-content: space-between; align-items: center; padding: 8px 16px; background: {UI_THEME['panel_bg']}; border-radius: 10px; border: 1px solid {UI_THEME['panel_border']}; margin-bottom: 12px;">
            <div style="font-size: 1.3rem; font-weight: 700; color: {UI_THEME['primary_accent']}; letter-spacing: 1px;">
                ⚡ STELLANTIS <span style="color: #F5F7FA;">COGNITIVE COCKPIT BRAIN</span>
            </div>
            <div style="font-size: 0.85rem; color: {UI_THEME['text_secondary']};">
                STATUS: <span style="color: {UI_THEME['success_accent']}; font-weight: 600;">ACTIVE PIPELINE</span> | ENGINE: CPU-FRIENDLY MULTI-THREADED
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Persistent containers for continuous UI updates
    main_container = st.empty()

    while True:
        state, raw_frame, annotated_frame = orchestrator.get_latest_data()
        profile = orchestrator.personalization_engine.get_profile(state.driver_id)
        held_count = orchestrator.notification_manager.get_held_count()

        with main_container.container():
            # Top Section: Video Stream (Left 60%) + Risk Gauge & Profile (Right 40%)
            col_video, col_right = st.columns([1.3, 1.0])

            with col_video:
                render_video_panel(annotated_frame if annotated_frame is not None else raw_frame)

            with col_right:
                # Plotly Risk Gauge Dial
                gauge_fig = render_risk_gauge(state.risk_score, state.risk_level)
                st.plotly_chart(gauge_fig, use_container_width=True, config={'displayModeBar': False})

                # Driver Profile Card
                render_profile_card(profile)

            # Hero Section: AI Reasoning Panel (Full Width - Visual Hero)
            render_reasoning_panel(state)

            # Bottom Telemetry Bar: 4 Metrics Columns
            c1, c2, c3, c4 = st.columns(4)

            with c1:
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-title">ATTENTION SCORE</div>
                        <div class="metric-value" style="color: {UI_THEME['primary_accent']};">{int(state.attention_score)}</div>
                        <div style="font-size: 0.75rem; color: {UI_THEME['text_secondary']}; margin-top: 4px;">GAZE: {state.gaze_direction.upper()}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with c2:
                fatigue_color = UI_THEME["success_accent"] if state.eye_closure_duration_ms < 400 else (UI_THEME["warning_accent"] if state.eye_closure_duration_ms < 800 else UI_THEME["danger_accent"])
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-title">EYE CLOSURE (MS)</div>
                        <div class="metric-value" style="color: {fatigue_color};">{int(state.eye_closure_duration_ms)}</div>
                        <div style="font-size: 0.75rem; color: {UI_THEME['text_secondary']}; margin-top: 4px;">YAWNS (5m): {state.yawn_count_last_5min}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with c3:
                emotion_icon = "😐"
                if state.emotion == "happy": emotion_icon = "😊"
                elif state.emotion in ["angry", "fear"]: emotion_icon = "⚠️"
                elif state.emotion == "sad": emotion_icon = "😔"

                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-title">EMOTION & STRESS</div>
                        <div class="metric-value" style="font-size: 1.4rem;">{state.emotion.capitalize()} {emotion_icon}</div>
                        <div style="font-size: 0.75rem; color: {UI_THEME['text_secondary']}; margin-top: 4px;">STRESS INDEX: {int(state.stress_level)}/100</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with c4:
                render_notification_feed(state, held_count)

        time.sleep(0.06) # Update loop ~15-20 FPS


if __name__ == "__main__":
    main()
