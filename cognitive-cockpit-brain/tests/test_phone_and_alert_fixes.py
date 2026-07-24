"""Tests for stuck alarm modal fix, severity matching, and YOLOv8 phone detection state machine.

Deliverable 3 Tests
-------------------
(a) Flicker doesn't fire an event: raw detection present for < confirm_duration_s (0.8s) -> 0 events.
(b) Sustained episode fires exactly once: phone visible for 4+ seconds -> 1 event.
(c) Stable event ID auto-dismisses: repeated parent re-renders with identical ID do NOT reset countdown timer.
(d) Severity matches score: severity_from_score produces expected LOW / MODERATE / HIGH / CRITICAL for all ranges.
"""

from __future__ import annotations

import time
from unittest.mock import MagicMock
import numpy as np
import pytest

from backend.cv_engine.phone_state_machine import PhoneDistractionStateMachine
from backend.cv_engine.yolo_phone import YoloPhoneDetector
from backend.core.event_bus import EventBus
from backend.core.alert_manager import AlertManager
from backend.core.severity import severity_from_score


# ─── (a) Single flickered YOLO detection does NOT fire an event ──────────────

def test_phone_flicker_does_not_fire_event():
    sm = PhoneDistractionStateMachine(
        confirm_duration_s=0.8,
        clear_duration_s=1.0,
        cooldown_duration_s=3.0,
    )
    start_t = 100.0

    # Start candidate at 100.0s
    active, events = sm.update(raw_phone_detected=True, now=start_t)
    assert not active
    assert len(events) == 0

    # Flickered off at 100.3s (< 0.8s confirm duration)
    active, events = sm.update(raw_phone_detected=False, now=start_t + 0.3)
    assert not active
    assert len(events) == 0
    assert sm.state_name == "CLEAR"


# ─── (b) Sustained phone-use episode (4+ seconds) fires exactly ONE event ──

def test_sustained_phone_episode_fires_exactly_once():
    sm = PhoneDistractionStateMachine(
        confirm_duration_s=0.8,
        clear_duration_s=1.0,
        cooldown_duration_s=3.0,
    )
    all_events = []
    start_t = 100.0

    # Simulate 4 seconds of continuous phone detection at ~10Hz (40 updates)
    for step in range(40):
        t = start_t + (step * 0.1)
        active, events = sm.update(raw_phone_detected=True, now=t)
        all_events.extend(events)

    assert len(all_events) == 1, f"Expected exactly 1 event, got {len(all_events)}: {all_events}"
    assert all_events[0] == "phone_detected"
    assert sm.is_active


# ─── Cadenced YOLO inference test (every 3rd frame produces wall-clock timing) ──

def test_cadenced_inference_timing():
    detector = YoloPhoneDetector(
        object_detector=None,
        confirm_duration_s=0.8,
        clear_duration_s=1.0,
        cooldown_duration_s=3.0,
    )
    # Mock detector to return True
    detector.detector.detect = MagicMock()
    mock_out = MagicMock()
    mock_out.phone_detected = True
    mock_out.phone_near_hand = True
    mock_out.bottle_detected = False
    detector.detector.detect.return_value = mock_out

    all_events = []
    start_t = 100.0

    dummy_frame = np.zeros((100, 100, 3), dtype=np.uint8)

    # Simulate 15 FPS camera where inference runs only on every 3rd frame (indices 0, 3, 6, ...)
    for frame_idx in range(30):
        t = start_t + (frame_idx / 15.0)  # 2 seconds total
        run_yolo = (frame_idx % 3 == 0)
        _, active, events = detector.process_frame(frame=dummy_frame, run_inference=run_yolo, now=t)
        all_events.extend(events)

    assert len(all_events) == 1
    assert all_events[0] == "phone_detected"


# ─── (c) AlertManager generates stable ID and severity_from_score ─────────

def test_alert_manager_stable_id_and_severity():
    eb = EventBus()
    mock_speak = MagicMock()
    am = AlertManager(event_bus=eb, speak_fn=mock_speak)

    eb.publish("fatigue_detected", {
        "driver_id": "Guest",
        "fatigue_score": 45.0,  # 45 -> MODERATE
    })

    alert1 = am.current_alert
    assert alert1 is not None
    assert alert1.severity == "MODERATE"
    assert "MODERATE FATIGUE WARNING" in alert1.title
    assert alert1.id.startswith("FATIGUE-")

    # Re-ticking AlertManager does NOT change alert1.id
    am.tick()
    alert2 = am.current_alert
    assert alert2.id == alert1.id


# ─── (d) Severity table single source of truth verification ───────────────

def test_severity_from_score_table():
    assert severity_from_score(0.0) == "LOW"
    assert severity_from_score(28.5) == "LOW"
    assert severity_from_score(30.0) == "MODERATE"
    assert severity_from_score(54.9) == "MODERATE"
    assert severity_from_score(55.0) == "HIGH"
    assert severity_from_score(79.9) == "HIGH"
    assert severity_from_score(80.0) == "CRITICAL"
    assert severity_from_score(100.0) == "CRITICAL"
