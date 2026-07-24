"""PhoneDistractionStateMachine — event-driven, time-based phone distraction detector.

Uses hysteresis state transitions to filter single-frame false positives / flickers:
States: CLEAR -> CANDIDATE -> ACTIVE -> COOLDOWN -> CLEAR

- CANDIDATE: raw phone detected; must persist continuously for >= confirm_duration_s (e.g. 0.8s)
  before transitioning to ACTIVE (prevents flicker / motion blur false alarms).
- ACTIVE: confirmed phone use episode. Transition to COOLDOWN occurs only after phone is absent
  for >= clear_duration_s (e.g. 1.0s).
- COOLDOWN: cooldown window for cooldown_duration_s (e.g. 3.0s) before re-triggering.

All durations are wall-clock time (time.monotonic()), making event timing FPS-independent.
"""

from __future__ import annotations

import time
from enum import Enum, auto
from typing import List, Tuple
from loguru import logger


class _PhoneState(Enum):
    CLEAR     = auto()
    CANDIDATE = auto()
    ACTIVE    = auto()
    COOLDOWN  = auto()


class PhoneDistractionStateMachine:
    """Anti-flicker state machine for phone distraction detection.

    Parameters
    ----------
    confirm_duration_s:
        Phone must be continuously detected for this many seconds to enter ACTIVE state.
    clear_duration_s:
        Phone must be absent for this many seconds before ACTIVE state ends.
    cooldown_duration_s:
        Cooldown window after an active episode ends before a new episode can start.
    """

    def __init__(
        self,
        confirm_duration_s: float = 0.8,
        clear_duration_s: float = 1.0,
        cooldown_duration_s: float = 3.0,
    ) -> None:
        self.confirm_dur = confirm_duration_s
        self.clear_dur = clear_duration_s
        self.cooldown_dur = cooldown_duration_s

        self._state: _PhoneState = _PhoneState.CLEAR
        self._state_entered: float = 0.0
        self._absent_since: float | None = None

    @property
    def state_name(self) -> str:
        return self._state.name

    @property
    def is_active(self) -> bool:
        return self._state == _PhoneState.ACTIVE

    def update(self, raw_phone_detected: bool, now: float | None = None) -> Tuple[bool, List[str]]:
        """Update state machine with raw frame phone detection status.

        Parameters
        ----------
        raw_phone_detected:
            True if cell phone object is detected in the current frame.
        now:
            Optional wall-clock timestamp (defaults to time.monotonic()).

        Returns
        -------
        (is_active, events_list)
            is_active: bool (True if currently in ACTIVE confirmed state)
            events_list: list of emitted event strings (e.g. ["phone_detected"])
        """
        if now is None:
            now = time.monotonic()

        events: List[str] = []
        state = self._state

        if state == _PhoneState.CLEAR:
            if raw_phone_detected:
                self._transition(_PhoneState.CANDIDATE, now)

        elif state == _PhoneState.CANDIDATE:
            if not raw_phone_detected:
                # Flickered off before confirm duration -> reset to CLEAR
                self._transition(_PhoneState.CLEAR, now)
            elif (now - self._state_entered) >= self.confirm_dur:
                # Sustained phone detection confirmed -> ACTIVE
                self._transition(_PhoneState.ACTIVE, now)
                self._absent_since = None
                events.append("phone_detected")
                logger.info("PhoneDistractionStateMachine: ACTIVE phone distraction confirmed.")

        elif state == _PhoneState.ACTIVE:
            if not raw_phone_detected:
                if self._absent_since is None:
                    self._absent_since = now
                elif (now - self._absent_since) >= self.clear_dur:
                    # Phone absent long enough -> transition to COOLDOWN
                    self._transition(_PhoneState.COOLDOWN, now)
                    self._absent_since = None
                    logger.info("PhoneDistractionStateMachine: Phone distraction ended -> COOLDOWN.")
            else:
                self._absent_since = None

        elif state == _PhoneState.COOLDOWN:
            if (now - self._state_entered) >= self.cooldown_dur:
                self._transition(_PhoneState.CLEAR, now)

        return self.is_active, events

    def _transition(self, new_state: _PhoneState, now: float) -> None:
        self._state = new_state
        self._state_entered = now
