"""Decision Engine for cognitive risk fusion and natural language reasoning synthesis.

Constructs full explanatory reasoning chains for every driver state.
"""

from dataclasses import dataclass
from backend.config.settings import RISK_WEIGHTS, RISK_THRESHOLDS
from backend.state import SharedDriverState


@dataclass
class DecisionEvaluation:
    risk_level: str
    fused_score: float
    reasoning: str
    recommendation: str


class DecisionEngine:
    """Fuses physical/emotional signals into risk level and explanatory reasoning sentence."""

    def evaluate(self, state: SharedDriverState) -> DecisionEvaluation:
        fatigue = state.scores.fatigue_score
        distraction = state.scores.distraction_score
        stress = state.emotion.stress_estimate
        phone_usage = 100.0 if state.objects.phone_near_hand else (60.0 if state.objects.phone_detected else 0.0)

        fused = (
            (fatigue * RISK_WEIGHTS["fatigue"]) +
            (distraction * RISK_WEIGHTS["distraction"]) +
            (stress * RISK_WEIGHTS["emotion_stress"]) +
            (phone_usage * RISK_WEIGHTS["phone_usage"])
        )

        # Safety override thresholds
        if state.vision.eye_closure_duration_ms >= 800.0:
            fused = max(fused, 85.0)

        if state.objects.phone_near_hand and state.vision.gaze_direction != "road":
            fused = max(fused, 88.0)

        fused_score = round(min(100.0, max(0.0, fused)), 1)

        risk_level = "LOW"
        for level, (low_b, high_b) in RISK_THRESHOLDS.items():
            if low_b <= fused_score <= high_b:
                risk_level = level
                break

        if fused_score > 100.0:
            risk_level = "CRITICAL"

        # Synthesize Human-Readable Reasoning Chain
        causes = []
        if state.vision.eye_closure_duration_ms >= 800.0:
            causes.append(f"eye closure duration reached {int(state.vision.eye_closure_duration_ms)}ms (exceeding 800ms safety threshold)")
        elif state.vision.eye_closure_duration_ms > 300.0:
            causes.append(f"eye closure detected at {int(state.vision.eye_closure_duration_ms)}ms")

        if state.vision.yawn_count_last_5min > 0:
            causes.append(f"{state.vision.yawn_count_last_5min} yawn(s) detected in the last 5 minutes")

        if state.objects.phone_near_hand:
            causes.append("active mobile phone usage detected in driver hand region")
        elif state.objects.phone_detected:
            causes.append("cell phone detected inside cockpit area")

        if state.vision.gaze_direction != "road":
            causes.append(f"driver gaze direction is diverted ({state.vision.gaze_direction.upper()}) away from the road")

        if state.emotion.label == "stressed" or state.emotion.stress_estimate > 40.0:
            causes.append(f"heightened stress detected (stress index: {int(state.emotion.stress_estimate)}/100)")

        driver_name = state.profile.name

        if not causes:
            reasoning = (
                f"Driver {driver_name} is alert and attentive. "
                f"Eye closure ({int(state.vision.eye_closure_duration_ms)}ms) and gaze patterns are within normal safety range. No intervention needed."
            )
        else:
            reasoning = (
                f"Driver {driver_name} evaluated at {risk_level} risk (Composite Score: {int(fused_score)}/100) because: " +
                "; ".join(causes) + f". Attention score fell to {int(state.scores.attention_score)}/100."
            )

        # Recommendation Synthesis
        if risk_level == "CRITICAL":
            recommendation = "CRITICAL: Trigger immediate acoustic voice alarm, steering haptic pulse, and emergency pullover guidance."
        elif risk_level == "HIGH":
            recommendation = "HIGH: Issue voice alert warning, increase cabin climate airflow, and suppress non-essential notifications."
        elif risk_level == "MODERATE":
            recommendation = "MODERATE: Display ambient amber lighting alert and suggest coffee rest stop."
        else:
            recommendation = "None — continue standard monitoring."

        return DecisionEvaluation(
            risk_level=risk_level,
            fused_score=fused_score,
            reasoning=reasoning,
            recommendation=recommendation
        )
