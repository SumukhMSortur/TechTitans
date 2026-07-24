"""Unit tests for backend RiskAnalyzer score calculation."""

from backend.core.risk_analyzer import RiskAnalyzer


def test_calculate_scores_nominal():
    """Verify nominal state outputs low fatigue and distraction scores."""
    att, fat, dist = RiskAnalyzer.calculate_scores(
        eye_closure_duration_ms=50.0,
        yawn_count_5m=0,
        blink_count_60s=12,
        gaze_direction="road",
        head_pose={"yaw": 0.0, "pitch": 0.0, "roll": 0.0},
        stress_estimate=10.0,
        phone_detected=False,
        phone_near_hand=False
    )
    assert fat == 0.0
    assert dist == 0.0
    assert att == 100.0


def test_calculate_scores_drowsy_and_phone():
    """Verify eye closure and phone in hand trigger high fatigue and distraction scores."""
    att, fat, dist = RiskAnalyzer.calculate_scores(
        eye_closure_duration_ms=900.0,
        yawn_count_5m=2,
        blink_count_60s=28,
        gaze_direction="left",
        head_pose={"yaw": 30.0, "pitch": 0.0, "roll": 0.0},
        stress_estimate=50.0,
        phone_detected=True,
        phone_near_hand=True
    )
    assert fat >= 70.0
    assert dist >= 80.0
    assert att <= 40.0
