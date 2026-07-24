"""DeepFace facial emotion analysis and identity recognition module.

Performs facial emotion analysis (dominant emotion, stress index calculation)
and face identification against enrolled driver photos in data/enrolled_drivers/.
Includes robust contingency error handling.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import cv2
import numpy as np
from loguru import logger

from config.settings import settings


@dataclass
class EmotionIdentityResult:
    """Structure holding facial emotion and identity recognition outputs."""
    dominant_emotion: str = "neutral"
    emotion_confidence: float = 0.0
    stress_estimate: float = 0.0     # 0-100 derived from negative emotion probabilities
    driver_id: str = "unknown_driver"
    status: str = "active"           # 'active' or 'unavailable'


class EmotionIdentityAnalyzer:
    """DeepFace wrapper with graceful error handling and contingency fallback."""

    def __init__(self, db_path: Path = settings.ENROLLED_DRIVERS_DIR) -> None:
        """Initialize analyzer and verify drivers folder structure."""
        self.db_path = db_path
        self.db_path.mkdir(parents=True, exist_ok=True)
        self.deepface_available: bool = True
        logger.info(f"Emotion & Identity analyzer target folder: {self.db_path}")

    def analyze_emotion_and_identity(self, frame: np.ndarray) -> EmotionIdentityResult:
        """Analyze frame for dominant emotion, stress index, and facial identity match.

        Args:
            frame: Input image array.

        Returns:
            EmotionIdentityResult dataclass object.
        """
        if frame is None or frame.size == 0:
            return EmotionIdentityResult(status="unavailable")

        try:
            from deepface import DeepFace
        except ImportError:
            logger.warning("DeepFace package is not available. Running contingency mode.")
            return EmotionIdentityResult(dominant_emotion="unavailable", status="unavailable")

        result = EmotionIdentityResult()

        # 1. Emotion & Stress Analysis
        try:
            emotion_res = DeepFace.analyze(
                img_path=frame,
                actions=['emotion'],
                enforce_detection=False,
                silent=True
            )

            if emotion_res and isinstance(emotion_res, list) and len(emotion_res) > 0:
                res = emotion_res[0]
                dominant = res.get('dominant_emotion', 'neutral')
                emotions = res.get('emotion', {})
                confidence = float(emotions.get(dominant, 0.0))

                # Calculate stress index derived from angry, fear, disgust, and sadness
                angry = emotions.get('angry', 0.0)
                fear = emotions.get('fear', 0.0)
                disgust = emotions.get('disgust', 0.0)
                sad = emotions.get('sad', 0.0)

                stress_score = (angry * 0.4) + (fear * 0.3) + (disgust * 0.15) + (sad * 0.15)
                stress_score = min(100.0, max(0.0, stress_score))

                result.dominant_emotion = str(dominant)
                result.emotion_confidence = round(confidence, 1)
                result.stress_estimate = round(stress_score, 1)

        except Exception as e:
            logger.warning(f"DeepFace emotion analysis exception caught: {e}")
            result.dominant_emotion = "unavailable"
            result.status = "unavailable"

        # 2. Identity Matching
        try:
            # Check if any driver directories with images exist
            driver_subdirs = [d for d in self.db_path.iterdir() if d.is_dir()]
            has_photos = any(any(d.glob("*.jpg")) or any(d.glob("*.png")) for d in driver_subdirs)

            if has_photos:
                dfs = DeepFace.find(
                    img_path=frame,
                    db_path=str(self.db_path),
                    model_name="VGG-Face",
                    enforce_detection=False,
                    silent=True
                )

                if dfs and isinstance(dfs, list) and len(dfs) > 0 and not dfs[0].empty:
                    matched_path = dfs[0].iloc[0]['identity']
                    matched_dir = Path(matched_path).parent.name
                    result.driver_id = matched_dir
                    logger.debug(f"Matched identity: {result.driver_id}")

        except Exception as e:
            logger.warning(f"DeepFace identity matching exception caught: {e}")
            # Keep default 'unknown_driver'

        return result


_emotion_identity_instance = EmotionIdentityAnalyzer()

def analyze_emotion_and_identity(frame: np.ndarray) -> EmotionIdentityResult:
    """Module contract function for analyzing emotion and identity."""
    return _emotion_identity_instance.analyze_emotion_and_identity(frame)
