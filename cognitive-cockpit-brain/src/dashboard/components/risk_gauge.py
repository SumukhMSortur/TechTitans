"""Plotly Risk Gauge Dial component for Cockpit Dashboard.

Renders an animated automotive-grade risk gauge dial with smooth transitions
and color-coded threshold zones (LOW, MODERATE, HIGH, CRITICAL).
"""

import plotly.graph_objects as go
from config.settings import UI_THEME


def render_risk_gauge(risk_score: float, risk_level: str) -> go.Figure:
    """Build Plotly indicator gauge chart.

    Args:
        risk_score: Numerical risk score (0-100).
        risk_level: Current risk level classification string.

    Returns:
        Plotly Figure object.
    """
    # Color based on risk level
    if risk_level == "LOW":
        bar_color = UI_THEME["success_accent"]
    elif risk_level == "MODERATE":
        bar_color = UI_THEME["warning_accent"]
    else:
        bar_color = UI_THEME["danger_accent"]

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=risk_score,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': f"COMPOSITE COGNITIVE RISK", 'font': {'size': 14, 'color': UI_THEME["text_secondary"], 'family': UI_THEME["font_family_heading"]}},
            number={
                'suffix': " / 100",
                'font': {'size': 36, 'color': UI_THEME["text_primary"], 'family': UI_THEME["font_family_mono"]}
            },
            gauge={
                'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': UI_THEME["panel_border"]},
                'bar': {'color': bar_color, 'thickness': 0.3},
                'bgcolor': UI_THEME["panel_bg"],
                'borderwidth': 1,
                'bordercolor': UI_THEME["panel_border"],
                'steps': [
                    {'range': [0, 30], 'color': 'rgba(46, 212, 122, 0.1)'},
                    {'range': [30, 55], 'color': 'rgba(255, 176, 32, 0.1)'},
                    {'range': [55, 80], 'color': 'rgba(255, 59, 78, 0.15)'},
                    {'range': [80, 100], 'color': 'rgba(255, 59, 78, 0.3)'}
                ],
                'threshold': {
                    'line': {'color': bar_color, 'width': 4},
                    'thickness': 0.8,
                    'value': risk_score
                }
            }
        )
    )

    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font={'color': UI_THEME["text_primary"], 'family': UI_THEME["font_family_heading"]},
        height=220,
        margin=dict(l=25, r=25, t=35, b=15)
    )

    return fig
