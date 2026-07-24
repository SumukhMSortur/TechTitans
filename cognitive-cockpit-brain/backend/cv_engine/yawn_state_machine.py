"""YawnStateMachine — event-driven, time-based yawn detection.

Replaces the frame-count-based MAR threshold check in DrowsinessTracker.

State transitions
-----------------
NO_YAWN
  → CANDIDATE   when MAR ≥ mar_enter_threshold
CANDIDATE
  → NO_YAWN     if MAR drops below mar_exit_threshold before confirm_duration_s
  → YAWNING     after mouth has been open ≥ confirm_duration_s (counted as yawn!)
YAWNING
  → COOLDOWN    once MAR has stayed below mar_exit_threshold for close_confirm_duration_s
COOLDOWN
  → NO_YAWN     after cooldown_duration_s has elapsed

All durations are wall-clock seconds so behaviour is FPS-independent.
"""

from __future__ import annotations

import time
from enum import Enum, auto
from typing import Optional

from loguru import logger


class _YawnState(Enum):
    NO_YAWN   = auto()
    CANDIDATE = auto()
    YAWNING   = auto()
    COOLDOWN  = auto()


class YawnStateMachine:
    """One yawn event → exactly one yawn_count increment.

    Parameters
    ----------
    mar_enter_threshold:
        MAR must rise to or above this to start a candidate window.
    mar_exit_threshold:
        MAR must drop to or below this to close the mouth (< enter to create
        a hysteresis dead-zone that absorbs jitter near the boundary).
    confirm_duration_s:
        Mouth must stay open for this long before the open is considered a
        real yawn candidate (filters brief talking / blinking artefacts).
    close_confirm_duration_s:
        Mouth must stay closed for this long before the yawn is counted and
        the state machine transitions to COOLDOWN.
    cooldown_duration_s:
        After a yawn is counted, ignore MAR entirely for this many seconds.
    """

    def __init__(
        self,
        mar_enter_threshold: float = 0.60,
        mar_exit_threshold: float  = 0.50,
        confirm_duration_s: float  = 0.50,
        close_confirm_duration_s: float = 0.30,
        cooldown_duration_s: float = 1.50,
    ) -> None:
        self.mar_enter     = mar_enter_threshold
        self.mar_exit      = mar_exit_threshold
        self.confirm_dur   = confirm_duration_s
        self.close_dur     = close_confirm_duration_s
        self.cooldown_dur  = cooldown_duration_s

        self._state: _YawnState          = _YawnState.NO_YAWN
        self._state_entered: float       = 0.0   # wall clock when we entered current state
        self._mouth_closed_since: Optional[float] = None

        self.yawn_count: int             = 0
        self._yawn_timestamps: list[float] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def update(self, mar: float, face_detected: bool) -> tuple[int, bool]:
        """Feed one MAR sample.

        Returns
        -------
        (yawn_count_last_5min, is_currently_yawning)
        """
        now = time.monotonic()

        if not face_detected:
            # Reset transient state; don't count a non-face frame as mouth-closed.
            self._reset_to_no_yawn(now)
            return self._count_5m(now), False

        self._tick(mar, now)

        is_yawning = self._state == _YawnState.YAWNING
        return self._count_5m(now), is_yawning

    @property
    def state_name(self) -> str:
        return self._state.name

    # ------------------------------------------------------------------
    # Internal state machine
    # ------------------------------------------------------------------

    def _tick(self, mar: float, now: float) -> None:
        state = self._state

        if state == _YawnState.NO_YAWN:
            if mar >= self.mar_enter:
                self._transition(_YawnState.CANDIDATE, now)
                self._mouth_closed_since = None

        elif state == _YawnState.CANDIDATE:
            if mar < self.mar_exit:
                # Mouth closed before confirm window elapsed — not a yawn.
                self._reset_to_no_yawn(now)
            elif (now - self._state_entered) >= self.confirm_dur:
                # Confirmed open long enough → treat as real yawn onset.
                self._transition(_YawnState.YAWNING, now)
                self._mouth_closed_since = None
                logger.debug("YawnStateMachine: yawn ONSET confirmed.")

        elif state == _YawnState.YAWNING:
            if mar < self.mar_exit:
                # Track how long mouth has been closed.
                if self._mouth_closed_since is None:
                    self._mouth_closed_since = now
                elif (now - self._mouth_closed_since) >= self.close_dur:
                    # Mouth stayed closed long enough → yawn is done.
                    self._register_yawn(now)
            else:
                # Mouth opened again — reset close timer.
                self._mouth_closed_since = None

        elif state == _YawnState.COOLDOWN:
            if (now - self._state_entered) >= self.cooldown_dur:
                self._reset_to_no_yawn(now)

    def _transition(self, new_state: _YawnState, now: float) -> None:
        self._state         = new_state
        self._state_entered = now

    def _reset_to_no_yawn(self, now: float) -> None:
        self._state              = _YawnState.NO_YAWN
        self._state_entered      = now
        self._mouth_closed_since = None

    def _register_yawn(self, now: float) -> None:
        self.yawn_count += 1
        self._yawn_timestamps.append(now)
        logger.info(f"YawnStateMachine: yawn #{self.yawn_count} registered (wall clock).")
        self._transition(_YawnState.COOLDOWN, now)
        self._mouth_closed_since = None

    def _count_5m(self, now: float) -> int:
        cutoff = now - 300.0
        self._yawn_timestamps = [t for t in self._yawn_timestamps if t >= cutoff]
        return len(self._yawn_timestamps)
