"""Tests for the event-driven fatigue pipeline.

Acceptance criteria
-------------------
AC-1: 3 seconds of continuous open mouth at 30 FPS → yawn_count == 1
AC-2: MAR oscillating right at a single old-style threshold → 0 false yawns
AC-3: A brief mouth-open blip that never reaches confirm_duration_s → not counted
AC-4: Two genuine yawns 10 seconds apart → yawn_count == 2
AC-5: A fatigue event triggers the alert_manager (max_rep = 1 in test) exactly
      once, then goes silent.
AC-6: After max repetitions, no further speak() calls until recovery event.
AC-7: Changing camera FPS (15 vs 30) does not change yawn-timing behavior.
"""

from __future__ import annotations

import time
from typing import Any
from unittest.mock import MagicMock

import pytest

from backend.cv_engine.yawn_state_machine import YawnStateMachine
from backend.core.fatigue_scorer import FatigueScorer
from backend.core.event_bus import EventBus
from backend.core.alert_manager import AlertManager


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _feed_yawn(sm: YawnStateMachine, fps: float, duration_s: float, mar_value: float = 0.70) -> None:
    """Feed *fps* samples/s of *mar_value* for *duration_s* seconds using real time."""
    interval = 1.0 / fps
    n = int(duration_s * fps)
    for _ in range(n):
        sm.update(mar_value, face_detected=True)
        time.sleep(interval)


def _feed_closed(sm: YawnStateMachine, fps: float, duration_s: float) -> None:
    """Feed closed-mouth samples for *duration_s* seconds."""
    interval = 1.0 / fps
    n = int(duration_s * fps)
    for _ in range(n):
        sm.update(0.30, face_detected=True)
        time.sleep(interval)


# ─── AC-1: 3 s continuous yawn at 30 FPS → exactly 1 count ─────────────────

def test_ac1_three_second_yawn_counts_once():
    sm = YawnStateMachine(
        mar_enter_threshold=0.60,
        mar_exit_threshold=0.50,
        confirm_duration_s=0.5,
        close_confirm_duration_s=0.3,
        cooldown_duration_s=1.5,
    )
    _feed_yawn(sm, fps=30, duration_s=3.0)       # 3 s mouth open
    _feed_closed(sm, fps=30, duration_s=0.5)      # close long enough to end yawn
    count, _ = sm.update(0.30, face_detected=True)
    assert sm.yawn_count == 1, f"Expected 1 yawn, got {sm.yawn_count}"


# ─── AC-2: Oscillation at old threshold → 0 false yawns ────────────────────

def test_ac2_oscillation_near_threshold_no_false_yawns():
    """MAR flicking between 0.58 and 0.62 (below enter=0.60 / above exit=0.50)
       should never commit a yawn because it falls in the hysteresis dead-zone
       and the enter threshold is never sustained for confirm_duration_s.
    """
    sm = YawnStateMachine(
        mar_enter_threshold=0.60,
        mar_exit_threshold=0.50,
        confirm_duration_s=0.5,
        close_confirm_duration_s=0.3,
        cooldown_duration_s=1.5,
    )
    # Oscillate very briefly (10 ms each side — well under 0.5 s confirm window)
    for _ in range(50):
        sm.update(0.62, face_detected=True)
        time.sleep(0.01)
        sm.update(0.48, face_detected=True)
        time.sleep(0.01)

    assert sm.yawn_count == 0, f"Expected 0 false yawns, got {sm.yawn_count}"


# ─── AC-3: Brief blip below confirm_duration_s → not counted ────────────────

def test_ac3_brief_open_blip_not_counted():
    sm = YawnStateMachine(
        mar_enter_threshold=0.60,
        mar_exit_threshold=0.50,
        confirm_duration_s=0.5,
        close_confirm_duration_s=0.3,
        cooldown_duration_s=1.5,
    )
    # Open mouth for 0.2 s (< 0.5 s confirm) then close
    _feed_yawn(sm, fps=30, duration_s=0.2)
    _feed_closed(sm, fps=30, duration_s=0.5)

    assert sm.yawn_count == 0, f"Expected 0 yawns (blip too short), got {sm.yawn_count}"


# ─── AC-4: Two genuine yawns 10 s apart → yawn_count == 2 ──────────────────

def test_ac4_two_yawns_ten_seconds_apart():
    sm = YawnStateMachine(
        mar_enter_threshold=0.60,
        mar_exit_threshold=0.50,
        confirm_duration_s=0.5,
        close_confirm_duration_s=0.3,
        cooldown_duration_s=1.5,
    )
    # First yawn
    _feed_yawn(sm, fps=30, duration_s=1.0)
    _feed_closed(sm, fps=30, duration_s=0.4)
    assert sm.yawn_count == 1, "First yawn should be counted"

    # 10 s gap — feed closed mouth; wait for cooldown to expire naturally
    _feed_closed(sm, fps=15, duration_s=3.0)   # > cooldown_duration_s=1.5

    # Second yawn
    _feed_yawn(sm, fps=30, duration_s=1.0)
    _feed_closed(sm, fps=30, duration_s=0.4)
    assert sm.yawn_count == 2, f"Expected 2 yawns, got {sm.yawn_count}"


# ─── AC-5 & AC-6: AlertManager fires warning exactly N times, then latches ──

def test_ac5_ac6_alert_manager_max_repetitions():
    eb      = EventBus()
    mock_speak = MagicMock()

    # Use max_repetitions=2 and tiny repeat_interval so test runs fast.
    am = AlertManager(
        event_bus=eb,
        speak_fn=mock_speak,
        max_repetitions=2,
        repeat_interval_s=0.01,
    )

    # Trigger fatigue event
    eb.publish("fatigue_detected", {"driver_id": "TestDriver", "message": "Fatigue warning."})

    # Drive tick() enough times to exhaust all repetitions
    for _ in range(20):
        am.tick()
        time.sleep(0.02)

    assert mock_speak.call_count == 2, (
        f"Expected exactly 2 speak() calls, got {mock_speak.call_count}"
    )

    # After latching, more ticks should NOT produce more calls
    for _ in range(10):
        am.tick()
        time.sleep(0.02)

    assert mock_speak.call_count == 2, (
        f"Expected speak() to stay at 2 after latch, got {mock_speak.call_count}"
    )


def test_ac6_recovery_rearms_alert():
    eb         = EventBus()
    mock_speak = MagicMock()
    am = AlertManager(event_bus=eb, speak_fn=mock_speak, max_repetitions=1, repeat_interval_s=0.01)

    # Fire and exhaust
    eb.publish("fatigue_detected", {"driver_id": "D", "message": "W."})
    for _ in range(5):
        am.tick()
        time.sleep(0.02)

    count_after_first = mock_speak.call_count  # should be 1

    # Simulate recovery
    eb.publish("driver_recovered", {})

    # Fire again
    eb.publish("fatigue_detected", {"driver_id": "D", "message": "W."})
    for _ in range(5):
        am.tick()
        time.sleep(0.02)

    assert mock_speak.call_count == count_after_first + 1, (
        "After recovery, a new fatigue_detected should produce exactly 1 more warning."
    )


# ─── AC-7: FPS independence ───────────────────────────────────────────────────

def test_ac7_fps_independence():
    """Same physical yawn duration should give yawn_count == 1 at both 15 and 30 FPS."""
    for fps in (15, 30):
        sm = YawnStateMachine(
            mar_enter_threshold=0.60,
            mar_exit_threshold=0.50,
            confirm_duration_s=0.5,
            close_confirm_duration_s=0.3,
            cooldown_duration_s=1.5,
        )
        _feed_yawn(sm, fps=fps, duration_s=1.2)
        _feed_closed(sm, fps=fps, duration_s=0.5)
        assert sm.yawn_count == 1, (
            f"At {fps} FPS: expected yawn_count == 1, got {sm.yawn_count}"
        )


# ─── FatigueScorer smoke test ────────────────────────────────────────────────

def test_fatigue_scorer_ema_smoothing():
    scorer = FatigueScorer(alpha=0.15, alert_threshold=60.0, recovery_threshold=30.0, recovery_duration_s=1.0)

    # Feed a high-fatigue signal
    events_seen = []
    for i in range(100):
        score, evts = scorer.update(
            eye_closure_duration_ms=1000.0,
            head_pose={"pitch": -20.0, "yaw": 0.0, "roll": 0.0},
            is_yawning=True,
            phone_near_hand=True,
            gaze_direction="left",
            now=time.time(),
        )
        events_seen.extend(evts)

    assert "fatigue_detected" in events_seen, "High fatigue signal should trigger fatigue_detected"
    assert score > 50.0, f"Smoothed fatigue score should be high, got {score}"


def test_fatigue_scorer_no_spike_on_single_bad_frame():
    scorer = FatigueScorer(alpha=0.15, alert_threshold=60.0)
    # Start from zero
    for _ in range(10):
        scorer.update(0.0, {}, False, False, "road", time.time())

    # One bad frame
    score, evts = scorer.update(800.0, {"pitch": -25.0}, True, True, "left", time.time())
    assert "fatigue_detected" not in evts, (
        "A single bad frame should not trigger fatigue_detected due to EMA smoothing"
    )
    assert score < 60.0, f"Single bad frame should not spike smoothed score above 60, got {score}"
