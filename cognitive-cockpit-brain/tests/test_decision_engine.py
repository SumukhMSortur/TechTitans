"""Unit tests for backend DecisionEngine reasoning output synthesis."""

from backend.core.decision_engine import DecisionEngine
from backend.state import SharedDriverState, VisionState, ObjectsState, EmotionState, ScoresState


def test_decision_engine_nominal_reasoning():
    """Nominal state must produce human-readable alert sentence."""
    engine = DecisionEngine()
    state = SharedDriverState()
    result = engine.evaluate(state)
    assert result.risk_level == "LOW"
    assert "alert and attentive" in result.reasoning
    assert "normal safety range" in result.reasoning


def test_decision_engine_critical_eye_closure():
    """Eye closure > 800ms must force CRITICAL risk level and explanation."""
    engine = DecisionEngine()
    state = SharedDriverState(
        vision=VisionState(eye_closure_duration_ms=920.0, yawn_count_last_5min=2),
        scores=ScoresState(fatigue_score=85.0, attention_score=35.0)
    )
    result = engine.evaluate(state)
    assert result.risk_level == "CRITICAL"
    assert "920ms" in result.reasoning
    assert "exceeding 800ms safety threshold" in result.reasoning
