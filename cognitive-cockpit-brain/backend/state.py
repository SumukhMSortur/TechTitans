"""Thread-safe Shared Driver State schema matching the exact Section 4 JSON contract.

This is the single source of truth contract streamed via WebSockets to the frontend dashboard.
"""

import threading
import time
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class ProfileState(BaseModel):
    driver_id: str = "unknown_driver"
    name: str = "Guest Driver"
    matched: bool = False
    theme: str = "CYBER_NEON"
    temp_pref: float = 21.0
    playlist: str = "Stellantis Radio"
    driving_history_summary: str = "Guest session active. No prior biometric profile recorded."


class VisionState(BaseModel):
    ear: float = 0.30
    mar: float = 0.15
    head_pose: dict[str, float] = Field(default_factory=lambda: {"yaw": 0.0, "pitch": 0.0, "roll": 0.0})
    gaze_direction: str = "road"
    eye_closure_duration_ms: float = 0.0
    blink_count_last_60s: int = 0
    yawn_count_last_5min: int = 0


class ObjectsState(BaseModel):
    phone_detected: bool = False
    phone_near_hand: bool = False
    bottle_detected: bool = False


class EmotionState(BaseModel):
    label: str = "calm"
    stress_estimate: float = 0.0
    confidence: float = 0.90


class ScoresState(BaseModel):
    attention_score: float = 100.0
    fatigue_score: float = 0.0
    distraction_score: float = 0.0
    risk_level: str = "LOW"


class NotificationItem(BaseModel):
    id: int
    text: str
    priority: str                       # 'normal' | 'safety'
    held: bool = False
    bypassed_hold: bool = False


class SystemHealthState(BaseModel):
    fps: float = 15.0
    performance_mode: bool = False
    modules_degraded: list[str] = Field(default_factory=list)


class AlertEventState(BaseModel):
    id: str                             # Stable unique event ID (e.g. "FATIGUE-1721829000")
    type: str                           # "FATIGUE" | "PHONE_DISTRACTION" | "OCCUPANT_LEFT_BEHIND"
    title: str                          # e.g. "MODERATE FATIGUE WARNING" or "CRITICAL DROWSINESS ALARM"
    message: str                        # Human readable reasoning string matching composite score
    composite_score: float = 0.0        # Composite risk/fatigue score (0-100)
    severity: str = "LOW"               # Derived strictly from severity_from_score(composite_score)
    timestamp: float = Field(default_factory=time.time)
    dismiss_duration_s: float = 15.0    # Window for auto-dismiss timer in UI


class SharedDriverState(BaseModel):
    """Full Cockpit Driver State schema."""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    timestamp: float = Field(default_factory=time.time)
    profile: ProfileState = Field(default_factory=ProfileState)
    vision: VisionState = Field(default_factory=VisionState)
    objects: ObjectsState = Field(default_factory=ObjectsState)
    emotion: EmotionState = Field(default_factory=EmotionState)
    scores: ScoresState = Field(default_factory=ScoresState)
    reasoning: str = "Driver is alert and attentive. Eye closure and gaze patterns are within normal range. No intervention needed."
    recommendation: str = "None — continue monitoring."
    drowsy: bool = False
    distracted: bool = False
    active_alert: Optional[AlertEventState] = None
    notifications: list[NotificationItem] = Field(default_factory=list)
    voice_command: Optional[str] = None
    gesture: Optional[str] = None
    input_gated: bool = False
    occupant_left_behind: bool = False
    system_health: SystemHealthState = Field(default_factory=SystemHealthState)



class ThreadSafeDriverState:
    """Thread-safe manager for SharedDriverState."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._state = SharedDriverState()

    def get_state(self) -> SharedDriverState:
        with self._lock:
            return self._state.model_copy(deep=True)

    def update_state(self, new_state: SharedDriverState) -> None:
        with self._lock:
            self._state = new_state

    def to_dict(self) -> dict:
        with self._lock:
            return self._state.model_dump()
