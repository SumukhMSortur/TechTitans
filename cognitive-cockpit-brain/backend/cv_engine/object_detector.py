"""YOLOv8n object detection for distraction items (cell phone, bottle, cup)."""

from dataclasses import dataclass
from typing import Optional
import cv2
import numpy as np
from loguru import logger
from ultralytics import YOLO


@dataclass
class DetectedObjectsOutput:
    phone_detected: bool = False
    phone_near_hand: bool = False
    bottle_detected: bool = False
    annotated_frame: Optional[np.ndarray] = None


class CockpitObjectDetector:
    """YOLOv8n wrapper for cockpit distraction objects."""

    TARGET_CLASSES = {67: "cell phone", 39: "bottle", 41: "cup"}

    def __init__(self, model_name: str = "yolov8n.pt") -> None:
        try:
            self.model = YOLO(model_name)
            logger.info("YOLOv8n object detector loaded.")
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            self.model = None

    def detect(self, frame: np.ndarray) -> DetectedObjectsOutput:
        if self.model is None or frame is None:
            return DetectedObjectsOutput()

        h, w, _ = frame.shape
        annotated = frame.copy()
        hand_zone_y = int(0.45 * h)

        phone_detected = False
        phone_near_hand = False
        bottle_detected = False

        try:
            results = self.model(frame, verbose=False, classes=list(self.TARGET_CLASSES.keys()))
            for r in results:
                for box in r.boxes:
                    cls_id = int(box.cls[0].item())
                    conf = float(box.conf[0].item())
                    if conf < 0.35:
                        continue

                    label = self.TARGET_CLASSES.get(cls_id, "object")
                    x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                    cy = (y1 + y2) // 2

                    if label == "cell phone":
                        phone_detected = True
                        if cy >= hand_zone_y:
                            phone_near_hand = True
                    elif label in ["bottle", "cup"]:
                        bottle_detected = True

                    color = (0, 59, 255) if phone_near_hand else (0, 217, 255)
                    cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(
                        annotated,
                        f"{label} ({int(conf*100)}%)",
                        (x1, max(y1 - 8, 20)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        color,
                        2
                    )

            return DetectedObjectsOutput(
                phone_detected=phone_detected,
                phone_near_hand=phone_near_hand,
                bottle_detected=bottle_detected,
                annotated_frame=annotated
            )

        except Exception as e:
            logger.error(f"Error in YOLO object detection: {e}")
            return DetectedObjectsOutput()
