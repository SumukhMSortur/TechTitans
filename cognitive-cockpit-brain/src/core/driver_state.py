"""DriverState Pydantic model — the single source of truth runtime state object.

Validates and encapsulates all vision signals, emotional indicators, calculated scores,
fused risk level, reasoning chain, and notification queue status.
"""

from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class DriverState(BaseModel):
    """Pydantic model representing complete instantaneous driver and cockpit state."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    timestamp: datetime = Field(default_factory=datetime.now)
    driver_id: str = "unknown_driver"
    driver_name: str = "Guest Driver"
    emotion: str = "neutral"
    stress_level: float = 0.0                      # 0-100
    attention_score: float = 100.0                 # 0-100
    fatigue_score: float = 0.0                     # 0-100
    eye_closure_duration_ms: float = 0.0
    yawn_count_last_5min: int = 0
    gaze_direction: str = "road"                   # 'road' | 'left' | 'right' | 'down' | 'up'
    head_pose: dict[str, float] = Field(default_factory=lambda: {"yaw": 0.0, "pitch": 0.0, "roll": 0.0})
    phone_detected: bool = False
    phone_near_hand: bool = False
    risk_level: str = "LOW"                        # 'LOW' | 'MODERATE' | 'HIGH' | 'CRITICAL'
    risk_score: float = 0.0                        # Fused composite risk (0-100)
    reasoning: str = "Driver attentiveness is nominal. All telemetry parameters within safety threshold."
    recommendation: str = "Maintain current automated vehicle comfort settings."
    notification_action: str = "RELEASE"           # 'RELEASE' | 'HOLD' | 'SAFETY_BYPASS'
    fps: float = 15.0                              # Current system pipeline FPS
    last_updated: dict[str, float] = Field(default_factory=dict) # Timestamps per module readout
