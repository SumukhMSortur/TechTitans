"""Unit tests for DriverState Pydantic schema validation."""

from datetime import datetime
from src.core.driver_state import DriverState


def test_driver_state_default_values():
    """Verify DriverState initializes with valid defaults."""
    state = DriverState()
    assert state.driver_id == "unknown_driver"
    assert state.driver_name == "Guest Driver"
    assert state.attention_score == 100.0
    assert state.risk_level == "LOW"
    assert state.notification_action == "RELEASE"
    assert isinstance(state.timestamp, datetime)


def test_driver_state_custom_values():
    """Verify custom attributes set correctly on DriverState."""
    state = DriverState(
        driver_id="driver_1",
        driver_name="Alex Mercer",
        emotion="neutral",
        attention_score=45.0,
        eye_closure_duration_ms=950.0,
        phone_detected=True,
        phone_near_hand=True,
        risk_level="CRITICAL",
        notification_action="SAFETY_BYPASS"
    )
    assert state.driver_id == "driver_1"
    assert state.attention_score == 45.0
    assert state.eye_closure_duration_ms == 950.0
    assert state.phone_near_hand is True
    assert state.risk_level == "CRITICAL"
    assert state.notification_action == "SAFETY_BYPASS"
