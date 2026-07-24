"""Automotive HMI Cockpit Design System for Streamlit Dashboard.

Defines design tokens, color palette, custom CSS styles, fonts, and dark theme wrappers.
"""

from config.settings import UI_THEME


def get_custom_css() -> str:
    """Generate custom CSS styles matching OEM dark cockpit HMI design tokens.

    Returns:
        HTML style tag containing complete CSS rules.
    """
    return f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=JetBrains+Mono:wght@400;600;700&display=swap');

    /* Global Dark Cockpit Background Override */
    .stApp {{
        background-color: {UI_THEME['bg_color']} !important;
        color: {UI_THEME['text_primary']} !important;
        font-family: {UI_THEME['font_family_heading']} !important;
    }}

    /* Main Dashboard Container Padding */
    .block-container {{
        padding-top: 1.5rem !important;
        padding-bottom: 1rem !important;
        max-width: 1400px !important;
    }}

    /* Cockpit HMI Panel Container */
    .cockpit-panel {{
        background-color: {UI_THEME['panel_bg']};
        border: 1px solid {UI_THEME['panel_border']};
        border-radius: {UI_THEME['card_border_radius']};
        padding: 1.25rem;
        margin-bottom: 1rem;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4);
    }}

    /* Hero AI Reasoning Panel Styling */
    .hero-reasoning-panel {{
        background: linear-gradient(135deg, #131826 0%, #1A2235 100%);
        border: 1px solid #2A364F;
        border-left: 5px solid {UI_THEME['primary_accent']};
        border-radius: 12px;
        padding: 1.25rem 1.5rem;
        margin: 0.75rem 0;
        box-shadow: 0 6px 20px rgba(0, 217, 255, 0.08);
    }}

    .hero-reasoning-title {{
        color: {UI_THEME['primary_accent']};
        font-size: 0.85rem;
        font-weight: 700;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        margin-bottom: 0.4rem;
    }}

    .hero-reasoning-text {{
        color: {UI_THEME['text_primary']};
        font-size: 1.1rem;
        line-height: 1.5;
        font-weight: 400;
    }}

    .hero-recommendation-text {{
        color: {UI_THEME['warning_accent']};
        font-size: 0.95rem;
        font-weight: 600;
        margin-top: 0.5rem;
    }}

    /* Numeric Readouts & Monospace Fonts */
    .mono-readout {{
        font-family: {UI_THEME['font_family_mono']};
        font-weight: 700;
    }}

    /* Metric Cards */
    .metric-card {{
        background: {UI_THEME['panel_bg']};
        border: 1px solid {UI_THEME['panel_border']};
        border-radius: 12px;
        padding: 1rem;
        text-align: center;
    }}

    .metric-title {{
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: {UI_THEME['text_secondary']};
        margin-bottom: 0.3rem;
    }}

    .metric-value {{
        font-family: {UI_THEME['font_family_mono']};
        font-size: 1.8rem;
        font-weight: 700;
        color: {UI_THEME['text_primary']};
    }}

    /* Status Badges */
    .status-badge-low {{
        background-color: rgba(46, 212, 122, 0.15);
        color: {UI_THEME['success_accent']};
        padding: 4px 12px;
        border-radius: 20px;
        font-weight: 600;
        border: 1px solid {UI_THEME['success_accent']};
    }}

    .status-badge-moderate {{
        background-color: rgba(255, 176, 32, 0.15);
        color: {UI_THEME['warning_accent']};
        padding: 4px 12px;
        border-radius: 20px;
        font-weight: 600;
        border: 1px solid {UI_THEME['warning_accent']};
    }}

    .status-badge-high {{
        background-color: rgba(255, 59, 78, 0.15);
        color: {UI_THEME['danger_accent']};
        padding: 4px 12px;
        border-radius: 20px;
        font-weight: 600;
        border: 1px solid {UI_THEME['danger_accent']};
    }}

    /* Hide default Streamlit headers / footers */
    #MainMenu {{visibility: hidden;}}
    footer {{visibility: hidden;}}
    header {{visibility: hidden;}}
    </style>
    """
