"""Drowsiness tracking module — event-driven, time-based.

Tracks:
- Eye closure duration in milliseconds (wall-clock, FPS-independent).
- Blink count in a 60-second rolling window.
- Yawn count in a 5-minute rolling window via ``YawnStateMachine``.

The old frame-count-based MAR check is fully replaced by ``YawnStateMachine``
so that one physical yawn → exactly one yawn_count increment, regardless of FPS.
"""

from __future__ import annotations

import time
from typing import Optional

from backend.config.settings import settings
from backend.cv_engine.yawn_state_machine import YawnStateMachine


class DrowsinessTracker:
    """Tracks fatigue indicators over time."""

    def __init__(self) -> None:
        self.eye_closed_start_time: Optional[float] = None
        self.blink_timestamps: list[float] = []

        # Event-driven yawn detector (replaces frame-count MAR check).
        self._yawn_sm = YawnStateMachine(
            mar_enter_threshold    = 0.60,   # must exceed this to open a candidate
            mar_exit_threshold     = 0.50,   # must drop below this to close mouth
            confirm_duration_s     = 0.50,   # mouth must stay open ≥ 0.5s
            close_confirm_duration_s = 0.30, # mouth must stay closed ≥ 0.3s to end yawn
            cooldown_duration_s    = 1.50,   # ignore MAR for 1.5s after each yawn
        )

    # ------------------------------------------------------------------
    # Properties forwarded from the state machine
    # ------------------------------------------------------------------

    @property
    def yawn_count(self) -> int:
        return self._yawn_sm.yawn_count

    @property
    def yawn_state(self) -> str:
        return self._yawn_sm.state_name

    # ------------------------------------------------------------------
    # Main update
    # ------------------------------------------------------------------

    def update(self, ear: float, mar: float, face_detected: bool) -> tuple[float, int, int, bool]:
        """Update fatigue signals.

        Parameters
        ----------
        ear:
            Eye Aspect Ratio (float, lower = more closed).
        mar:
            Mouth Aspect Ratio (float, higher = wider open).
        face_detected:
            Whether a face was found in this frame.

        Returns
        -------
        (eye_closure_duration_ms, blink_count_last_60s, yawn_count_last_5min, is_drowsy)
        """
        now = time.time()

        if not face_detected:
            self.eye_closed_start_time = None
            yawns_5m, _ = self._yawn_sm.update(0.0, face_detected=False)
            blinks = self._clean_blinks(now)
            return 0.0, blinks, yawns_5m, False

        # ── Eye closure tracking ────────────────────────────────────────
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

        blinks = self._clean_blinks(now)

        # ── Yawn state machine (time-based, FPS-independent) ───────────
        yawns_5m, is_yawning_now = self._yawn_sm.update(mar, face_detected=True)

        # ── Drowsy determination ────────────────────────────────────────
        is_drowsy = (
            eye_closure_ms >= settings.EYE_CLOSURE_DROWSY_MS
            or yawns_5m >= 3
        )

        return round(eye_closure_ms, 1), blinks, yawns_5m, is_drowsy

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _clean_blinks(self, now: float) -> int:
        self.blink_timestamps = [t for t in self.blink_timestamps if now - t <= 60.0]
        return len(self.blink_timestamps)
