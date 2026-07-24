"""Facial Identity Recognition module using face_recognition (dlib) or feature fallback.

Matches captured camera faces against enrolled driver profiles in backend/profiles/enrolled_faces/.
Runs cadenced every ~1s (15 frames) to minimize CPU load.
"""

from pathlib import Path
from typing import Optional
import cv2
import numpy as np
from loguru import logger

from backend.config.settings import settings


class FaceIdentityRecognizer:
    """Matches driver face identity against pre-encoded enrolled drivers."""

    def __init__(self, enrolled_dir: Path = settings.ENROLLED_FACES_DIR) -> None:
        self.enrolled_dir = enrolled_dir
        self.enrolled_dir.mkdir(parents=True, exist_ok=True)
        self.known_encodings: list[np.ndarray] = []
        self.known_driver_ids: list[str] = []
        self.load_enrolled_faces()

    def load_enrolled_faces(self) -> None:
        """Load and compute face encodings for all enrolled driver reference images."""
        self.known_encodings.clear()
        self.known_driver_ids.clear()

        try:
            import face_recognition
        except ImportError:
            logger.warning("face_recognition package not installed. Identity matching will use guest defaults.")
            return

        driver_dirs = [d for d in self.enrolled_dir.iterdir() if d.is_dir()]
        for ddir in driver_dirs:
            driver_id = ddir.name
            img_files = list(ddir.glob("*.jpg")) + list(ddir.glob("*.png"))
            for img_path in img_files:
                try:
                    img = face_recognition.load_image_file(str(img_path))
                    encs = face_recognition.face_encodings(img)
                    if encs:
                        self.known_encodings.append(encs[0])
                        self.known_driver_ids.append(driver_id)
                except Exception as e:
                    logger.error(f"Error encoding {img_path}: {e}")

        logger.info(f"Loaded {len(self.known_encodings)} face encodings across {len(set(self.known_driver_ids))} driver(s)")

    def identify_driver(self, frame: np.ndarray) -> tuple[str, bool]:
        """Identify driver from frame.

        Args:
            frame: OpenCV BGR image ndarray.

        Returns:
            Tuple of (driver_id_string, matched_boolean).
        """
        if not self.known_encodings or frame is None:
            return "unknown_driver", False

        try:
            import face_recognition
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            locations = face_recognition.face_locations(rgb, model="hog")
            if not locations:
                return "unknown_driver", False

            encs = face_recognition.face_encodings(rgb, locations)
            if not encs:
                return "unknown_driver", False

            encoding = encs[0]
            matches = face_recognition.compare_faces(self.known_encodings, encoding, tolerance=0.55)
            distances = face_recognition.face_distance(self.known_encodings, encoding)

            if True in matches:
                best_idx = int(np.argmin(distances))
                if matches[best_idx]:
                    driver_id = self.known_driver_ids[best_idx]
                    return driver_id, True

        except Exception as e:
            logger.warning(f"Exception during face identification: {e}")

        return "unknown_driver", False
