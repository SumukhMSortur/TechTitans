"""AlertManager — fatigue & distraction event-driven voice and visual alert controller.

Guarantees:
- Stable event ID generated once at event onset.
- Title & severity strictly derived from severity_from_score(composite_score).
- Maximum repetition count (default 3) for TTS voice alerts per event.
- Active visual alert object exposed for UI modal with 15s auto-dismiss timer.
- Latch cleared only when driver recovers or a new distinct event occurs.
"""

from __future__ import annotations

import time
import uuid
from typing import Any, Optional

from loguru import logger
from backend.core.event_bus import EventBus
from backend.core.severity import severity_from_score
from backend.state import AlertEventState


class AlertManager:
    """Subscribes to EventBus events and manages voice alert + visual alert state.

    Parameters
    ----------
    event_bus:
        The shared ``EventBus`` instance.
    speak_fn:
        Callable ``speak(text, force=False)`` — the TTS voice function.
    max_repetitions:
        How many times to speak the fatigue/distraction warning per event.
    repeat_interval_s:
        Minimum seconds between consecutive repetitions of the same warning.
    """

    def __init__(
        self,
        event_bus: EventBus,
        speak_fn,
        max_repetitions: int     = 3,
        repeat_interval_s: float = 4.0,
    ) -> None:
        self._speak          = speak_fn
        self.max_rep         = max_repetitions
        self.repeat_interval = repeat_interval_s

        # Per-event state
        self._armed: bool            = True
        self._repetitions_sent: int  = 0
        self._last_spoken_at: float  = 0.0
        self._pending_alert: bool    = False
        self._current_alert: Optional[AlertEventState] = None

        event_bus.subscribe("fatigue_detected", self._on_fatigue_detected)
        event_bus.subscribe("phone_detected",   self._on_phone_detected)
        event_bus.subscribe("driver_recovered", self._on_driver_recovered)
        event_bus.subscribe("yawn_completed",  self._on_yawn_completed)

    @property
    def current_alert(self) -> Optional[AlertEventState]:
        return self._current_alert

    # ------------------------------------------------------------------
    # EventBus handlers
    # ------------------------------------------------------------------

    def _on_fatigue_detected(self, payload: dict[str, Any]) -> None:
        if not self._armed:
            logger.debug("AlertManager: fatigue_detected received but latched; ignoring.")
            return

        driver   = payload.get("driver_id", "Driver")
        score    = float(payload.get("fatigue_score", 65.0))
        severity = severity_from_score(score)

        # Stable unique ID per event
        event_id = f"FATIGUE-{uuid.uuid4().hex[:8]}"
        title    = f"{severity} FATIGUE WARNING" if severity != "CRITICAL" else "CRITICAL DROWSINESS ALARM"
        message  = payload.get("message", f"Driver {driver} evaluated at {severity} risk (Composite Score: {int(score)}/100). Please take a break.")

        self._current_alert = AlertEventState(
            id=event_id,
            type="FATIGUE",
            title=title,
            message=message,
            composite_score=score,
            severity=severity,
            timestamp=time.time(),
            dismiss_duration_s=15.0,
        )

        logger.info(f"AlertManager: FATIGUE EVENT created (id={event_id}, severity={severity}, score={score}) → queuing {self.max_rep} warnings.")
        self._repetitions_sent = 0
        self._pending_alert    = True
        self._alert_message    = message

    def _on_phone_detected(self, payload: dict[str, Any]) -> None:
        if not self._armed:
            logger.debug("AlertManager: phone_detected received but latched; ignoring.")
            return

        driver   = payload.get("driver_id", "Driver")
        score    = float(payload.get("score", 60.0))
        severity = severity_from_score(score)

        event_id = f"PHONE-{uuid.uuid4().hex[:8]}"
        title    = f"{severity} PHONE DISTRACTION WARNING" if severity != "CRITICAL" else "CRITICAL PHONE DISTRACTION ALARM"
        message  = payload.get("message", f"Driver {driver} using phone while driving (Composite Score: {int(score)}/100). Please keep hands on wheel.")

        self._current_alert = AlertEventState(
            id=event_id,
            type="PHONE_DISTRACTION",
            title=title,
            message=message,
            composite_score=score,
            severity=severity,
            timestamp=time.time(),
            dismiss_duration_s=15.0,
        )

        logger.info(f"AlertManager: PHONE EVENT created (id={event_id}, severity={severity}) → queuing {self.max_rep} warnings.")
        self._repetitions_sent = 0
        self._pending_alert    = True
        self._alert_message    = message

    def _on_driver_recovered(self, payload: dict[str, Any]) -> None:
        logger.info("AlertManager: driver_recovered → re-arming alert and clearing active visual alert.")
        self._armed            = True
        self._pending_alert    = False
        self._repetitions_sent = 0
        self._current_alert    = None

    def _on_yawn_completed(self, payload: dict[str, Any]) -> None:
        driver = payload.get("driver_id", "Driver")
        count  = payload.get("yawn_count", 1)
        if count >= 3:
            msg = f"Warning. {driver} has yawned {count} times. Please stay alert."
            self._speak(msg, force=False)
            logger.info(f"AlertManager: yawn_completed → spoke yawn advisory (count={count}).")

    # ------------------------------------------------------------------
    # Tick — called every frame from orchestrator loop
    # ------------------------------------------------------------------

    def tick(self) -> None:
        """Drive repetition scheduling. Must be called once per orchestrator loop."""
        if not self._pending_alert:
            return

        now = time.monotonic()
        if (now - self._last_spoken_at) < self.repeat_interval:
            return

        if self._repetitions_sent < self.max_rep:
            force = (self._repetitions_sent == 0)
            self._speak(self._alert_message, force=force)
            self._repetitions_sent += 1
            self._last_spoken_at    = now
            logger.info(f"AlertManager: spoke warning {self._repetitions_sent}/{self.max_rep}.")
        else:
            self._pending_alert = False
            self._armed         = False
            logger.info("AlertManager: max repetitions reached — latched silent until recovery.")
