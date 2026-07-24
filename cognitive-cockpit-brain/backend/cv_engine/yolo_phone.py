"""YoloPhoneDetector — YOLOv8-backed phone detection with anti-flicker state machine.

Runs YOLOv8 object detection on cadenced frames (e.g. every 3rd frame ~10Hz) and feeds
the PhoneDistractionStateMachine with real wall-clock timestamps regardless of frame skipping.
"""

from __future__ import annotations

import time
from typing import List, Tuple
import numpy as np
from loguru import logger

from backend.cv_engine.object_detector import CockpitObjectDetector, DetectedObjectsOutput
from backend.cv_engine.phone_state_machine import PhoneDistractionStateMachine


class YoloPhoneDetector:
    """YOLOv8 phone detector wrapped with anti-flicker hysteresis state machine."""

    def __init__(
        self,
        object_detector: CockpitObjectDetector | None = None,
        confirm_duration_s: float = 0.8,
        clear_duration_s: float = 1.0,
        cooldown_duration_s: float = 3.0,
    ) -> None:
        self.detector = object_detector or CockpitObjectDetector()
        self.state_machine = PhoneDistractionStateMachine(
            confirm_duration_s=confirm_duration_s,
            clear_duration_s=clear_duration_s,
            cooldown_duration_s=cooldown_duration_s,
        )
        self.last_raw_detected: bool = False

    def process_frame(
        self,
        frame: np.ndarray,
        run_inference: bool = True,
        now: float | None = None,
    ) -> Tuple[DetectedObjectsOutput, bool, List[str]]:
        """Process one frame.

        Parameters
        ----------
        frame:
            Input BGR frame image.
        run_inference:
            Whether to run YOLOv8 model inference on this frame (cadence control).
            If False, reuses the last raw detection result while still ticking the state machine.
        now:
            Optional wall-clock timestamp (time.monotonic()).

        Returns
        -------
        (objects_output, is_phone_active, events_list)
        """
        if now is None:
            now = time.monotonic()

        if run_inference and frame is not None:
            out = self.detector.detect(frame)
            self.last_raw_detected = out.phone_detected or out.phone_near_hand
        else:
            out = DetectedObjectsOutput(phone_detected=self.last_raw_detected)

        is_active, events = self.state_machine.update(self.last_raw_detected, now=now)
        out.phone_near_hand = is_active or out.phone_near_hand
        out.phone_detected = is_active or out.phone_detected

        return out, is_active, events
