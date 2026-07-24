"""Decision Engine for cognitive driver state fusion and natural language reasoning synthesis.

Combines fatigue, distraction, emotion stress, and phone usage scores using explicit,
configurable weights from config/settings.py.
Generates full human-readable reasoning strings and actionable safety recommendations.
"""

from dataclasses import dataclass
from config.settings import RISK_WEIGHTS, RISK_THRESHOLDS
from src.core.driver_state import DriverState
from src.core.risk_analyzer import RiskAnalyzer


@dataclass
class DecisionResult:
    """Structure encapsulating fused risk evaluation results."""
    risk_score: float
    risk_level: str               # 'LOW' | 'MODERATE' | 'HIGH' | 'CRITICAL'
    reasoning: str                 # Full explanatory sentence chain
    recommendation: str            # Recommended cockpit action
    notification_action: str      # 'RELEASE' | 'HOLD' | 'SAFETY_BYPASS'


class DecisionEngine:
    """Fuses component risk scores into a cohesive risk assessment and reasoning explanation."""

    def evaluate(self, state: DriverState) -> DecisionResult:
        """Evaluate driver state signals, compute composite risk score, and generate explanation.

        Args:
            state: Current DriverState object containing raw signals.

        Returns:
            DecisionResult dataclass object.
        """
        # 1. Calculate Component Scores
        fatigue_score = RiskAnalyzer.calculate_fatigue_score(
            eye_closure_duration_ms=state.eye_closure_duration_ms,
            yawn_count_last_5min=state.yawn_count_last_5min,
            blink_count_60s=0 # Tracked within face_mesh_analyzer
        )
        
        distraction_score = RiskAnalyzer.calculate_distraction_score(
            gaze_direction=state.gaze_direction,
            attention_score=state.attention_score,
            head_pose=state.head_pose
        )

        emotion_stress_score = max(state.stress_level, 70.0 if state.emotion in ["angry", "fear"] else 0.0)

        phone_score = RiskAnalyzer.calculate_phone_usage_score(
            phone_detected=state.phone_detected,
            phone_near_hand=state.phone_near_hand
        )

        # 2. Weighted Score Fusion
        fused_risk_score = (
            (fatigue_score * RISK_WEIGHTS["fatigue"]) +
            (distraction_score * RISK_WEIGHTS["distraction"]) +
            (emotion_stress_score * RISK_WEIGHTS["emotion_stress"]) +
            (phone_score * RISK_WEIGHTS["phone_usage"])
        )

        # Safety override: phone held while looking away from road instantly raises risk score to >= 85
        if state.phone_near_hand and state.gaze_direction != "road":
            fused_risk_score = max(fused_risk_score, 88.0)

        # Safety override: eye closure exceeding drowsy threshold raises risk score to >= 85
        if state.eye_closure_duration_ms >= 800.0:
            fused_risk_score = max(fused_risk_score, 85.0)

        fused_risk_score = round(min(100.0, max(0.0, fused_risk_score)), 1)

        # 3. Classify Risk Level
        risk_level = "LOW"
        for level, (low_b, high_b) in RISK_THRESHOLDS.items():
            if low_b <= fused_risk_score <= high_b:
                risk_level = level
                break

        if fused_risk_score > 100.0:
            risk_level = "CRITICAL"

        # 4. Construct Explanatory Natural Language Reasoning Chain
        reason_parts: list[str] = []

        if state.eye_closure_duration_ms >= 800.0:
            reason_parts.append(
                f"Driver eye closure duration reached {int(state.eye_closure_duration_ms)}ms (exceeding safety threshold of 800ms)"
            )
        elif state.eye_closure_duration_ms > 300.0:
            reason_parts.append(f"Driver eye closure detected at {int(state.eye_closure_duration_ms)}ms")

        if state.yawn_count_last_5min > 0:
            reason_parts.append(f"{state.yawn_count_last_5min} yawn(s) detected in the last 5 minutes")

        if state.phone_detected:
            if state.phone_near_hand:
                reason_parts.append("active mobile device usage detected in driver hand region")
            else:
                reason_parts.append("mobile phone detected within cockpit area")

        if state.gaze_direction != "road":
            reason_parts.append(f"driver gaze direction is diverted ({state.gaze_direction.upper()}) away from the road")

        if state.emotion in ["angry", "fear", "sad"]:
            reason_parts.append(f"heightened stress detected (dominant emotion: {state.emotion.capitalize()})")

        if state.attention_score < 70.0:
            reason_parts.append(f"attention score dropped to {int(state.attention_score)}/100")

        # Synthesize complete natural language paragraph
        if not reason_parts:
            reasoning_str = (
                f"Driver {state.driver_name} is fully attentive with a high safety score of {int(state.attention_score)}/100. "
                "Eye aspect ratio, head orientation, and facial metrics are all nominal."
            )
        else:
            joined_causes = "; ".join(reason_parts)
            reasoning_str = (
                f"Driver {state.driver_name} evaluated at {risk_level} risk (Composite Score: {fused_risk_score}/100) because: {joined_causes}. "
                f"Attention score is currently {int(state.attention_score)}/100."
            )

        # 5. Determine Actionable Recommendation and Notification Policy
        if risk_level == "CRITICAL":
            recommendation = "CRITICAL: Trigger immediate haptic steering pulse, acoustic cabin chime, and emergency pullover guidance."
            notification_action = "SAFETY_BYPASS"
        elif risk_level == "HIGH":
            recommendation = "HIGH: Issue voice alert warning, increase cabin climate airflow, and suppress non-essential infotainment notifications."
            notification_action = "HOLD"
        elif risk_level == "MODERATE":
            recommendation = "MODERATE: Display subtle ambient lighting alert (amber) and offer driver rest stop suggestion."
            notification_action = "HOLD"
        else:
            recommendation = "LOW: Maintain normal infotainment flow and personal vehicle comfort profile."
            notification_action = "RELEASE"

        return DecisionResult(
            risk_score=fused_risk_score,
            risk_level=risk_level,
            reasoning=reasoning_str,
            recommendation=recommendation,
            notification_action=notification_action
        )


_decision_engine_instance = DecisionEngine()

def evaluate(state: DriverState) -> DecisionResult:
    """Module contract function to evaluate DriverState."""
    return _decision_engine_instance.evaluate(state)
