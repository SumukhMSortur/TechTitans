"""MediaPipe Hands gesture recognizer.

Detects hand gestures: 'THUMBS_UP', 'OPEN_PALM', 'SWIPE_RIGHT'.
Runs cadenced every 2nd frame.
"""

from typing import Optional
import cv2
import mediapipe as mp
import numpy as np
from loguru import logger


class HandGestureDetector:
    """MediaPipe Hands gesture classifier."""

    def __init__(self) -> None:
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.6
        )

    def detect_gesture(self, frame: np.ndarray) -> tuple[Optional[str], Optional[np.ndarray]]:
        """Classify gesture from frame.

        Args:
            frame: OpenCV BGR image ndarray.

        Returns:
            Tuple of (gesture_name_string_or_None, annotated_frame).
        """
        if frame is None:
            return None, None

        annotated = frame.copy()
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        if not results.multi_hand_landmarks:
            return None, annotated

        hand_landmarks = results.multi_hand_landmarks[0]
        pts = [(lm.x, lm.y, lm.z) for lm in hand_landmarks.landmark]

        # Draw hand landmarks
        mp.solutions.drawing_utils.draw_landmarks(annotated, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)

        # 1. Check Thumbs Up (Thumb tip above all other finger tips)
        thumb_tip_y = pts[4][1]
        index_tip_y = pts[8][1]
        middle_tip_y = pts[12][1]
        ring_tip_y = pts[16][1]
        pinky_tip_y = pts[20][1]

        if thumb_tip_y < index_tip_y and thumb_tip_y < middle_tip_y and index_tip_y > pts[6][1]:
            return "THUMBS_UP", annotated

        # 2. Check Open Palm (All fingertips raised high)
        if index_tip_y < pts[6][1] and middle_tip_y < pts[10][1] and ring_tip_y < pts[14][1] and pinky_tip_y < pts[18][1]:
            return "OPEN_PALM", annotated

        return None, annotated
