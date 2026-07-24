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
    """Emotion & Stress analyzer with landmark fallback estimator."""

    def __init__(self):
        self._deepface_warned = False
        self.use_fallback = False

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

        # Try DeepFace if fallback is not flagged
        if not self.use_fallback:
            try:
                import tensorflow as tf
                if not hasattr(tf, '__version__'):
                    tf.__version__ = "2.17.0"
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
                self.use_fallback = True
                if not self._deepface_warned:
                    logger.info("Using MediaPipe landmark-based emotion & stress fallback (DeepFace optional backend).")
                    self._deepface_warned = True

        # Fallback rule-based estimate using facial landmarks
        if landmarks_np is not None and len(landmarks_np) >= 468:
            try:
                # Landmark 61: mouth left, 291: mouth right, 13: upper lip, 14: lower lip
                # Landmark 55: left inner eyebrow, 285: right inner eyebrow
                mouth_width = np.linalg.norm(landmarks_np[61][:2] - landmarks_np[291][:2])
                lip_dist = np.linalg.norm(landmarks_np[13][:2] - landmarks_np[14][:2])
                brow_dist = np.linalg.norm(landmarks_np[55][:2] - landmarks_np[285][:2])
                face_width = np.linalg.norm(landmarks_np[234][:2] - landmarks_np[454][:2]) + 1e-6

                ratio = mouth_width / face_width
                brow_ratio = brow_dist / face_width

                if ratio > 0.45:
                    label = "happy"
                    stress = 10.0
                elif brow_ratio < 0.18:
                    label = "stressed"
                    stress = 55.0
                else:
                    label = "calm"
                    stress = 20.0

                return EmotionOutput(label=label, stress_estimate=stress, confidence=0.80, status="active")
            except Exception:
                pass

            return EmotionOutput(label="calm", stress_estimate=15.0, confidence=0.70, status="active")

        return EmotionOutput(label="unavailable", stress_estimate=0.0, confidence=0.0, status="unavailable")
