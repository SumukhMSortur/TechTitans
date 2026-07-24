"""Drowsiness tracking module.

Tracks eye closure duration in milliseconds, blink frequency in 60s window,
and yawn count in 5 minute window.
"""

import time
from typing import Optional
from backend.config.settings import settings


class DrowsinessTracker:
    """Tracks fatigue indicators over time."""

    def __init__(self) -> None:
        self.eye_closed_start_time: Optional[float] = None
        self.blink_timestamps: list[float] = []
        self.yawn_timestamps: list[float] = []
        self.is_currently_yawning: bool = False
        self.yawn_frame_counter: int = 0

    def update(self, ear: float, mar: float, face_detected: bool) -> tuple[float, int, int, bool]:
        """Update fatigue signals.

        Returns:
            Tuple of (eye_closure_duration_ms, blink_count_last_60s, yawn_count_last_5min, is_drowsy_bool).
        """
        now = time.time()
        if not face_detected:
            self.eye_closed_start_time = None
            return 0.0, len(self.blink_timestamps), len(self.yawn_timestamps), False

        eye_closure_ms = 0.0
        if ear < settings.EAR_THRESHOLD:
            if self.eye_closed_start_time is None:
                self.eye_closed_start_time = now
            eye_closure_ms = (now - self.eye_closed_start_time) * 1000.0
        else:
            if self.eye_closed_start_time is not None:
                duration = now - self.eye_closed_start_time
                if 0.1 <= duration <= 0.4:
                    self.blink_timestamps.append(now)
                self.eye_closed_start_time = None

        # Clean blink timestamps (> 60s)
        self.blink_timestamps = [t for t in self.blink_timestamps if now - t <= 60.0]

        # Yawn tracking
        if mar > settings.MAR_THRESHOLD:
            self.yawn_frame_counter += 1
            if self.yawn_frame_counter >= settings.YAWN_MIN_DURATION_FRAMES and not self.is_currently_yawning:
                self.is_currently_yawning = True
                self.yawn_timestamps.append(now)
        else:
            self.yawn_frame_counter = 0
            self.is_currently_yawning = False

        # Clean yawn timestamps (> 300s)
        self.yawn_timestamps = [t for t in self.yawn_timestamps if now - t <= 300.0]

        is_drowsy = eye_closure_ms >= settings.EYE_CLOSURE_DROWSY_MS or len(self.yawn_timestamps) >= 3
        return round(eye_closure_ms, 1), len(self.blink_timestamps), len(self.yawn_timestamps), is_drowsy
