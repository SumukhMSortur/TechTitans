"""FatigueScorer — EMA-smoothed, multi-signal fatigue score.

Replaces the raw per-frame weighted sum in RiskAnalyzer with an
exponential moving average (EMA) so that transient false face-detection
frames cannot spike the score and trigger false alerts.

Formula
-------
score_t = α × raw_t + (1 − α) × score_{t-1}

where raw_t is the weighted sum of the five boolean/scaled signals:
    0.40 · eye_closure_factor    (normalised 0-1 from duration ms)
    0.20 · head_down_factor
    0.15 · yawning_flag
    0.15 · phone_usage_flag
    0.10 · looking_away_flag

The output score is 0-100 (float) and is stable under brief detection glitches.
"""

from __future__ import annotations

from backend.config.settings import settings


class FatigueScorer:
    """EMA-smoothed fatigue scorer.

    Parameters
    ----------
    alpha:
        EMA weight for the current sample (0 < α ≤ 1).
        Smaller = smoother but slower to react; larger = faster but noisier.
    alert_threshold:
        Smoothed score above which a ``fatigue_detected`` event fires.
    recovery_threshold:
        Smoothed score that, once sustained below for *recovery_duration_s*,
        causes a ``driver_recovered`` event.
    recovery_duration_s:
        Seconds the score must stay below *recovery_threshold* before recovery.
    """

    def __init__(
        self,
        alpha: float             = 0.15,
        alert_threshold: float   = 60.0,
        recovery_threshold: float = 30.0,
        recovery_duration_s: float = 5.0,
    ) -> None:
        self.alpha              = alpha
        self.alert_threshold    = alert_threshold
        self.recovery_threshold = recovery_threshold
        self.recovery_duration_s = recovery_duration_s

        self._score: float              = 0.0
        self._in_fatigue_event: bool    = False
        self._below_recovery_since: float | None = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def score(self) -> float:
        """Current smoothed fatigue score 0-100."""
        return round(self._score, 1)

    def update(
        self,
        eye_closure_duration_ms: float,
        head_pose: dict,
        is_yawning: bool,
        phone_near_hand: bool,
        gaze_direction: str,
        now: float,
    ) -> tuple[float, list[str]]:
        """Consume one frame's signals, return (smoothed_score, events_list).

        *events_list* contains string keys from:
            ``"fatigue_detected"``   – score just crossed alert_threshold upward.
            ``"driver_recovered"``   – score recovered after previous alert.

        Callers should publish these via the EventBus.
        """
        raw = self._compute_raw(
            eye_closure_duration_ms=eye_closure_duration_ms,
            head_pose=head_pose,
            is_yawning=is_yawning,
            phone_near_hand=phone_near_hand,
            gaze_direction=gaze_direction,
        )
        self._score = self.alpha * raw + (1.0 - self.alpha) * self._score
        events = self._check_thresholds(now)
        return self.score, events

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _compute_raw(
        self,
        eye_closure_duration_ms: float,
        head_pose: dict,
        is_yawning: bool,
        phone_near_hand: bool,
        gaze_direction: str,
    ) -> float:
        # Eye closure: 0 at 0 ms, 1 at EYE_CLOSURE_DROWSY_MS
        eye_factor = min(1.0, eye_closure_duration_ms / max(1.0, settings.EYE_CLOSURE_DROWSY_MS))

        # Head down: pitch below -15° suggests head drooping
        pitch = head_pose.get("pitch", 0.0)
        head_down_factor = 1.0 if pitch < -15.0 else 0.0

        yawn_factor   = 1.0 if is_yawning else 0.0
        phone_factor  = 1.0 if phone_near_hand else 0.0
        gaze_factor   = 0.0 if gaze_direction == "road" else 1.0

        raw = (
            0.40 * eye_factor
            + 0.20 * head_down_factor
            + 0.15 * yawn_factor
            + 0.15 * phone_factor
            + 0.10 * gaze_factor
        ) * 100.0

        return min(100.0, max(0.0, raw))

    def _check_thresholds(self, now: float) -> list[str]:
        events: list[str] = []

        if not self._in_fatigue_event and self._score >= self.alert_threshold:
            self._in_fatigue_event    = True
            self._below_recovery_since = None
            events.append("fatigue_detected")

        elif self._in_fatigue_event and self._score < self.recovery_threshold:
            if self._below_recovery_since is None:
                self._below_recovery_since = now
            elif (now - self._below_recovery_since) >= self.recovery_duration_s:
                self._in_fatigue_event     = False
                self._below_recovery_since = None
                events.append("driver_recovered")
        else:
            # Score not below recovery threshold — reset the timer.
            if self._score >= self.recovery_threshold:
                self._below_recovery_since = None

        return events
