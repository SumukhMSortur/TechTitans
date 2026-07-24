"""YOLOv8n object detection for distraction items (cell phone, bottle, cup).

Filters pretrained COCO outputs and checks proximity to hand / steering area.
"""

from dataclasses import dataclass
from typing import Optional
import cv2
import numpy as np
from loguru import logger
from ultralytics import YOLO


@dataclass
class DetectedObject:
    """Structure representing an object detected by YOLOv8n."""
    label: str
    confidence: float
    bbox: tuple[int, int, int, int] # (x1, y1, x2, y2)
    near_hand_region: bool


class ObjectDetector:
    """YOLOv8n wrapper for automotive cockpit object detection."""

    # COCO class IDs of interest:
    # 67: cell phone, 39: bottle, 41: cup
    TARGET_CLASSES: dict[int, str] = {
        67: "cell phone",
        39: "bottle",
        41: "cup"
    }

    def __init__(self, model_name: str = "yolov8n.pt") -> None:
        """Initialize YOLO model."""
        try:
            self.model = YOLO(model_name)
            logger.info(f"YOLOv8n model initialized successfully ({model_name})")
        except Exception as e:
            logger.error(f"Error loading YOLO model: {e}")
            self.model = None

    def detect_objects(self, frame: np.ndarray) -> list[DetectedObject]:
        """Detect distraction objects in the frame and calculate hand region proximity.

        Args:
            frame: Input camera frame ndarray.

        Returns:
            List of DetectedObject dataclasses.
        """
        if self.model is None or frame is None:
            return []

        h, w, _ = frame.shape
        # Define approximate driver hand / lower frame zone (y > 0.45 * height)
        hand_zone_y_min = int(0.45 * h)

        try:
            # Run inference with targeted classes only
            results = self.model(frame, verbose=False, classes=list(self.TARGET_CLASSES.keys()))
            detected_items: list[DetectedObject] = []

            for r in results:
                boxes = r.boxes
                for box in boxes:
                    cls_id = int(box.cls[0].item())
                    conf = float(box.conf[0].item())
                    if conf < 0.35:
                        continue

                    label = self.TARGET_CLASSES.get(cls_id, "object")
                    x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())

                    # Check if center of bounding box falls in hand / lap region
                    center_y = (y1 + y2) // 2
                    near_hand = center_y >= hand_zone_y_min

                    detected_items.append(
                        DetectedObject(
                            label=label,
                            confidence=round(conf, 2),
                            bbox=(x1, y1, x2, y2),
                            near_hand_region=near_hand
                        )
                    )

            return detected_items

        except Exception as e:
            logger.error(f"Error during YOLO object detection: {e}")
            return []


_object_detector_instance = ObjectDetector()

def detect_objects(frame: np.ndarray) -> list[DetectedObject]:
    """Module contract function for detecting objects in a frame."""
    return _object_detector_instance.detect_objects(frame)
