"""Risk Analyzer module.

Calculates normalized fatigue score, distraction score, emotion stress score,
and phone usage score from raw vision signals.
"""

from config.settings import settings


class RiskAnalyzer:
    """Computes component risk scores (0-100) from raw driver indicators."""

    @staticmethod
    def calculate_fatigue_score(
        eye_closure_duration_ms: float,
        yawn_count_last_5min: int,
        blink_count_60s: int
    ) -> float:
        """Calculate normalized fatigue score (0-100).

        Args:
            eye_closure_duration_ms: Duration eyes have been continuously closed in ms.
            yawn_count_last_5min: Total yawns detected in recent window.
            blink_count_60s: Blinks recorded in last minute.

        Returns:
            Normalized fatigue score between 0.0 and 100.0.
        """
        score = 0.0

        # Prolonged eye closure (drowsiness / microsleep)
        if eye_closure_duration_ms >= settings.EYE_CLOSURE_DROWSY_MS:
            # Over 800ms closed -> high base fatigue
            score += 65.0 + min(35.0, (eye_closure_duration_ms - 800.0) / 20.0)
        elif eye_closure_duration_ms > 400.0:
            score += 30.0 + (eye_closure_duration_ms - 400.0) / 13.3

        # Yawn frequency component
        score += min(30.0, yawn_count_last_5min * 12.0)

        # High blink frequency (>25 blinks/min indicates eye strain/tiredness)
        if blink_count_60s > 25:
            score += min(15.0, (blink_count_60s - 25) * 1.5)

        return round(min(100.0, max(0.0, score)), 1)

    @staticmethod
    def calculate_distraction_score(
        gaze_direction: str,
        attention_score: float,
        head_pose: dict[str, float]
    ) -> float:
        """Calculate normalized distraction score (0-100).

        Args:
            gaze_direction: Direction driver gaze is pointing.
            attention_score: Calculated attention score (100 - penalties).
            head_pose: Dict containing yaw, pitch, roll angles.

        Returns:
            Distraction score between 0.0 and 100.0.
        """
        base_distraction = 100.0 - attention_score
        
        # Off-road gaze penalty
        if gaze_direction != "road":
            base_distraction += 25.0

        # Extreme head yaw (> 25 deg off center)
        yaw = abs(head_pose.get("yaw", 0.0))
        if yaw > 25.0:
            base_distraction += min(25.0, (yaw - 25.0) * 1.2)

        return round(min(100.0, max(0.0, base_distraction)), 1)

    @staticmethod
    def calculate_phone_usage_score(
        phone_detected: bool,
        phone_near_hand: bool
    ) -> float:
        """Calculate phone distraction risk score (0-100).

        Args:
            phone_detected: Whether a phone box was detected by YOLO.
            phone_near_hand: Whether phone is held in driver hand/steering region.

        Returns:
            Phone usage risk score (0.0, 60.0, or 100.0).
        """
        if phone_detected and phone_near_hand:
            return 100.0
        elif phone_detected:
            return 60.0
        return 0.0
