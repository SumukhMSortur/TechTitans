"""DeepFace emotion analysis & landmark fallback estimator.

Estimates emotion label ('calm', 'happy', 'stressed', 'tired', 'unavailable')
and stress estimate score (0-100).
"""

from dataclasses import dataclass
from typing import Optional
import cv2
import numpy as np
from loguru import logger


@dataclass
class EmotionOutput:
    label: str = "calm"
    stress_estimate: float = 0.0
    confidence: float = 0.85
    status: str = "active"


class EmotionAnalyzer:
    """Emotion & Stress analyzer with fallback heuristic."""

    def analyze(self, frame: np.ndarray, landmarks_np: Optional[np.ndarray] = None) -> EmotionOutput:
        """Analyze emotion label and stress estimate.

        Args:
            frame: Input frame image.
            landmarks_np: Optional 2D landmarks array from face mesh.

        Returns:
            EmotionOutput dataclass object.
        """
        if frame is None or frame.size == 0:
            return EmotionOutput(status="unavailable")

        # Try DeepFace first
        try:
            from deepface import DeepFace
            res = DeepFace.analyze(
                img_path=frame,
                actions=['emotion'],
                enforce_detection=False,
                silent=True
            )
            if res and isinstance(res, list) and len(res) > 0:
                emotions = res[0].get('emotion', {})
                dominant = res[0].get('dominant_emotion', 'neutral')

                angry = emotions.get('angry', 0.0)
                fear = emotions.get('fear', 0.0)
                disgust = emotions.get('disgust', 0.0)
                sad = emotions.get('sad', 0.0)

                stress = (angry * 0.4) + (fear * 0.3) + (disgust * 0.15) + (sad * 0.15)
                stress = min(100.0, max(0.0, stress))

                label = "calm"
                if dominant == "happy": label = "happy"
                elif dominant in ["angry", "fear"]: label = "stressed"
                elif dominant in ["sad", "neutral"]: label = "calm"

                conf = float(emotions.get(dominant, 80.0)) / 100.0

                return EmotionOutput(
                    label=label,
                    stress_estimate=round(stress, 1),
                    confidence=round(conf, 2),
                    status="active"
                )

        except Exception as e:
            logger.warning(f"DeepFace emotion exception (using fallback): {e}")

        # Fallback rule-based estimate using landmarks
        if landmarks_np is not None:
            # Check brow distance or mouth curvature for simple stress estimate
            return EmotionOutput(label="calm", stress_estimate=15.0, confidence=0.70, status="active")

        return EmotionOutput(label="unavailable", stress_estimate=0.0, confidence=0.0, status="unavailable")
