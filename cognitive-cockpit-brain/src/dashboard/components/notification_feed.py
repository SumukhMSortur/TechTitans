"""Notification Feed component for Cockpit Dashboard.

Displays status of incoming vehicle alerts, attentiveness hold queue count,
and voice alert queue status.
"""

import streamlit as st
from config.settings import UI_THEME
from src.core.driver_state import DriverState


def render_notification_feed(state: DriverState, held_count: int) -> None:
    """Render notification feed status card.

    Args:
        state: Current DriverState object.
        held_count: Total held notifications in queue.
    """
    action_color = UI_THEME["success_accent"]
    if state.notification_action == "HOLD":
        action_color = UI_THEME["warning_accent"]
    elif state.notification_action == "SAFETY_BYPASS":
        action_color = UI_THEME["danger_accent"]

    html = f"""
    <div class="cockpit-panel" style="height: 100%;">
        <div style="font-size: 0.75rem; color: {UI_THEME['text_secondary']}; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 0.3rem;">
            AUTOMOTIVE NOTIFICATION QUEUE
        </div>
        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.5rem;">
            <div>
                <span style="font-size: 0.85rem; color: {UI_THEME['text_secondary']};">POLICY:</span>
                <span style="font-size: 0.95rem; font-weight: 700; color: {action_color}; margin-left: 4px;">
                    {state.notification_action}
                </span>
            </div>
            <div>
                <span class="mono-readout" style="font-size: 1.1rem; color: {UI_THEME['text_primary']};">
                    {held_count} HELD
                </span>
            </div>
        </div>
        <div style="font-size: 0.8rem; color: {UI_THEME['text_secondary']}; line-height: 1.4;">
            {"🟢 All non-critical notifications flowing normally to cluster." if state.notification_action == "RELEASE" else ("⚠️ Distracted driver detected: non-essential notifications held until attention recovers." if state.notification_action == "HOLD" else "🚨 CRITICAL SAFETY BYPASS ACTIVE: Urgent audio/visual alerts override hold queue.")}
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)
