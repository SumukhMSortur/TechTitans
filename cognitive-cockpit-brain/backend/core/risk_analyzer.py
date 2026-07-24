"""Risk Analyzer for signal normalization and component score fusion."""

from backend.config.settings import settings


class RiskAnalyzer:
    """Computes fatigue_score, distraction_score, and composite scores."""

    @staticmethod
    def calculate_scores(
        eye_closure_duration_ms: float,
        yawn_count_5m: int,
        blink_count_60s: int,
        gaze_direction: str,
        head_pose: dict,
        stress_estimate: float,
        phone_detected: bool,
        phone_near_hand: bool
    ) -> tuple:
        """Calculate attention_score, fatigue_score, and distraction_score.

        Args:
            eye_closure_duration_ms: Duration eyes have been continuously closed.
            yawn_count_5m: Yawns counted in the last 5 minutes.
            blink_count_60s: Blinks in the last 60 seconds.
            gaze_direction: String indicating where driver is looking.
            head_pose: Dict with yaw, pitch, roll in degrees.
            stress_estimate: Emotion-derived stress index 0-100.
            phone_detected: Whether a phone is visible in frame.
            phone_near_hand: Whether phone is held in driver's hand zone.

        Returns:
            Tuple of (attention_score, fatigue_score, distraction_score) all 0-100.
        """
        # ─── Fatigue Score (0-100) ───────────────────────────────────────────
        fatigue = 0.0
        if eye_closure_duration_ms >= settings.EYE_CLOSURE_DROWSY_MS:
            fatigue += 70.0 + min(30.0, (eye_closure_duration_ms - 800.0) / 20.0)
        elif eye_closure_duration_ms > 300.0:
            fatigue += 30.0 + (eye_closure_duration_ms - 300.0) / 16.6

        fatigue += min(30.0, yawn_count_5m * 10.0)
        if blink_count_60s > 25:
            fatigue += min(15.0, (blink_count_60s - 25) * 1.5)

        fatigue_score = round(min(100.0, max(0.0, fatigue)), 1)

        # ─── Distraction Score (0-100) ───────────────────────────────────────
        distraction = 0.0
        if gaze_direction != "road":
            distraction += 45.0
        if phone_near_hand:
            distraction += 50.0
        elif phone_detected:
            distraction += 25.0

        yaw = abs(head_pose.get("yaw", 0.0))
        if yaw > 25.0:
            distraction += min(30.0, (yaw - 25.0) * 1.5)

        distraction_score = round(min(100.0, max(0.0, distraction)), 1)

        # ─── Attention Score (0-100) ─────────────────────────────────────────
        attention = 100.0 - (distraction_score * 0.6 + fatigue_score * 0.4)
        attention_score = round(min(100.0, max(0.0, attention)), 1)

        return attention_score, fatigue_score, distraction_score
