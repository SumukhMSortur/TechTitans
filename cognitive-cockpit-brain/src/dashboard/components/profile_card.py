"""Driver Profile Card component for Cockpit Dashboard.

Displays biometric identity match, personalized cabin greeting, active climate/playlist preferences,
and driving history summary.
"""

import streamlit as st
from config.settings import UI_THEME
from src.core.personalization_engine import DriverPersonalizationProfile


def render_profile_card(profile: DriverPersonalizationProfile) -> None:
    """Render driver profile card UI.

    Args:
        profile: DriverPersonalizationProfile object.
    """
    history_items = "".join([f"<li style='margin-bottom: 2px; font-size: 0.8rem; color: {UI_THEME['text_secondary']};'>{item}</li>" for item in profile.driving_history])

    html = f"""
    <div class="cockpit-panel" style="margin-bottom: 0px;">
        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.5rem;">
            <div>
                <span style="font-size: 0.75rem; color: {UI_THEME['text_secondary']}; text-transform: uppercase; letter-spacing: 1px;">IDENTIFIED DRIVER</span>
                <div style="font-size: 1.2rem; font-weight: 700; color: {UI_THEME['primary_accent']};">{profile.name}</div>
            </div>
            <div style="text-align: right;">
                <span style="font-size: 0.75rem; color: {UI_THEME['text_secondary']};">CLIMATE PREF</span>
                <div class="mono-readout" style="font-size: 1.1rem; color: {UI_THEME['text_primary']};">{profile.temperature_preference}°C</div>
            </div>
        </div>
        <div style="font-size: 0.85rem; color: {UI_THEME['text_primary']}; margin-bottom: 0.5rem; background: rgba(0, 217, 255, 0.05); padding: 6px 10px; border-radius: 6px; border-left: 3px solid {UI_THEME['primary_accent']};">
            🎵 <b>Active Media:</b> {profile.playlist}
        </div>
        <div style="font-size: 0.75rem; color: {UI_THEME['text_secondary']}; margin-bottom: 0.2rem; font-weight: 600;">DRIVING HISTORY SUMMARY</div>
        <ul style="padding-left: 1rem; margin: 0;">
            {history_items}
        </ul>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)
