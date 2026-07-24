"""AI Reasoning Panel component for Cockpit Dashboard.

Renders full-width human-readable explanation chain and actionable recommendations.
Visual hero panel designed for live demonstration readability.
"""

import streamlit as st
from config.settings import UI_THEME
from src.core.driver_state import DriverState


def render_reasoning_panel(state: DriverState) -> None:
    """Render hero AI reasoning explanation panel.

    Args:
        state: Current DriverState object containing reasoning string and recommendation.
    """
    badge_class = "status-badge-low"
    if state.risk_level == "MODERATE":
        badge_class = "status-badge-moderate"
    elif state.risk_level in ["HIGH", "CRITICAL"]:
        badge_class = "status-badge-high"

    html = f"""
    <div class="hero-reasoning-panel">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
            <div class="hero-reasoning-title">🧠 COGNITIVE REASONING ENGINE (EXPLAINABLE AI)</div>
            <div>
                <span class="{badge_class}">RISK LEVEL: {state.risk_level}</span>
            </div>
        </div>
        <div class="hero-reasoning-text">
            "{state.reasoning}"
        </div>
        <div class="hero-recommendation-text">
            ⚡ SYSTEM ACTION: {state.recommendation}
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)
