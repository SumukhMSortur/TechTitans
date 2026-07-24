"""MediaPipe Face Mesh Analyzer for fatigue, blink timing, yawn, head pose, and gaze.

Calculates Eye Aspect Ratio (EAR), Mouth Aspect Ratio (MAR), solvePnP 3D head pose estimation,
blink metrics, eye closure duration, and driver attention score.
"""

from dataclasses import dataclass, field
import time
from typing import Optional
import cv2
import mediapipe as mp
import numpy as np
from loguru import logger

from config.settings import settings


@dataclass
class FaceMeshResult:
    """Structure holding metrics calculated from MediaPipe face mesh landmarks."""
    ear_left: float = 0.30
    ear_right: float = 0.30
    ear_avg: float = 0.30
    blink_count_last_60s: int = 0
    eye_closure_duration_ms: float = 0.0
    mar: float = 0.15
    is_yawning: bool = False
    yawn_count_last_5min: int = 0
    head_pose: dict[str, float] = field(default_factory=lambda: {"yaw": 0.0, "pitch": 0.0, "roll": 0.0})
    gaze_direction: str = "road"
    attention_score: float = 100.0
    face_detected: bool = False
    annotated_frame: Optional[np.ndarray] = None


# MediaPipe Eye Landmark Indices
LEFT_EYE_LANDMARKS = [362, 385, 387, 263, 373, 380]
RIGHT_EYE_LANDMARKS = [33, 160, 158, 133, 153, 144]
MOUTH_LANDMARKS = [61, 291, 0, 17, 13, 14]

# Canonical 3D Face Model Points for PnP Head Pose Estimation
# 3D model points in millimeters
FACE_3D_MODEL = np.array([
    (0.0, 0.0, 0.0),             # Nose tip (landmark 1)
    (0.0, -330.0, -65.0),        # Chin (landmark 152)
    (-225.0, 170.0, -135.0),     # Left eye left corner (landmark 263)
    (225.0, 170.0, -135.0),      # Right eye right corner (landmark 33)
    (-150.0, -150.0, -125.0),    # Left Mouth corner (landmark 291)
    (150.0, -150.0, -125.0)      # Right Mouth corner (landmark 61)
], dtype=np.float64)

FACE_2D_LANDMARK_IDS = [1, 152, 263, 33, 291, 61]


class FaceMeshAnalyzer:
    """Class wrapper for continuous face mesh tracking and temporal signal tracking."""

    def __init__(self) -> None:
        """Initialize MediaPipe face mesh solution and tracking timers."""
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # Temporal state tracking
        self.eye_closed_start_time: Optional[float] = None
        self.blink_timestamps: list[float] = []
        self.yawn_timestamps: list[float] = []
        self.is_currently_yawning: bool = False
        self.yawn_frame_counter: int = 0

    def _calculate_ear(self, landmarks: np.ndarray, indices: list[int]) -> float:
        """Calculate Eye Aspect Ratio (EAR) for given landmark set.

        EAR = (||p2 - p6|| + ||p3 - p5||) / (2 * ||p1 - p4||)
        """
        p1 = landmarks[indices[0]]
        p2 = landmarks[indices[1]]
        p3 = landmarks[indices[2]]
        p4 = landmarks[indices[3]]
        p5 = landmarks[indices[4]]
        p6 = landmarks[indices[5]]

        dist_vertical_1 = np.linalg.norm(p2 - p6)
        dist_vertical_2 = np.linalg.norm(p3 - p5)
        dist_horizontal = np.linalg.norm(p1 - p4)

        if dist_horizontal < 1e-6:
            return 0.30
        return (dist_vertical_1 + dist_vertical_2) / (2.0 * dist_horizontal)

    def _calculate_mar(self, landmarks: np.ndarray) -> float:
        """Calculate Mouth Aspect Ratio (MAR).

        MAR = ||p3 - p4|| / ||p1 - p2||
        """
        p1 = landmarks[MOUTH_LANDMARKS[0]] # Left corner
        p2 = landmarks[MOUTH_LANDMARKS[1]] # Right corner
        p3 = landmarks[MOUTH_LANDMARKS[2]] # Upper lip
        p4 = landmarks[MOUTH_LANDMARKS[3]] # Lower lip

        vertical_dist = np.linalg.norm(p3 - p4)
        horizontal_dist = np.linalg.norm(p1 - p2)

        if horizontal_dist < 1e-6:
            return 0.15
        return vertical_dist / horizontal_dist

    def _estimate_head_pose(self, landmarks_2d: np.ndarray, image_shape: tuple[int, int]) -> tuple[dict[str, float], str]:
        """Estimate 3D head pose (Yaw, Pitch, Roll) using OpenCV solvePnP.

        Returns:
            Tuple of (dict of yaw/pitch/roll in degrees, gaze_direction_string).
        """
        h, w = image_shape
        image_points = np.array([landmarks_2d[idx] for idx in FACE_2D_LANDMARK_IDS], dtype=np.float64)

        # Camera intrinsic parameters approximation
        focal_length = w
        center = (w / 2, h / 2)
        camera_matrix = np.array([
            [focal_length, 0, center[0]],
            [0, focal_length, center[1]],
            [0, 0, 1]
        ], dtype=np.float64)

        dist_coeffs = np.zeros((4, 1), dtype=np.float64)

        success, rvec, tvec = cv2.solvePnP(
            FACE_3D_MODEL, image_points, camera_matrix, dist_coeffs, flags=cv2.SOLVEPNP_ITERATIVE
        )

        if not success:
            return {"yaw": 0.0, "pitch": 0.0, "roll": 0.0}, "road"

        rmat, _ = cv2.Rodrigues(rvec)
        # Decompose rotation matrix into Euler angles
        sy = np.sqrt(rmat[0, 0] * rmat[0, 0] + rmat[1, 0] * rmat[1, 0])
        singular = sy < 1e-6

        if not singular:
            pitch = np.arctan2(rmat[2, 1], rmat[2, 2])
            yaw = np.arctan2(-rmat[2, 0], sy)
            roll = np.arctan2(rmat[1, 0], rmat[0, 0])
        else:
            pitch = np.arctan2(-rmat[1, 2], rmat[1, 1])
            yaw = np.arctan2(-rmat[2, 0], sy)
            roll = 0.0

        yaw_deg = float(np.degrees(yaw))
        pitch_deg = float(np.degrees(pitch))
        roll_deg = float(np.degrees(roll))

        # Classify gaze / head pose direction
        gaze = "road"
        if yaw_deg > 20.0:
            gaze = "right"
        elif yaw_deg < -20.0:
            gaze = "left"
        elif pitch_deg < -15.0:
            gaze = "down"
        elif pitch_deg > 20.0:
            gaze = "up"

        return {"yaw": round(yaw_deg, 2), "pitch": round(pitch_deg, 2), "roll": round(roll_deg, 2)}, gaze

    def analyze_frame(self, frame: np.ndarray) -> FaceMeshResult:
        """Analyze frame for facial metrics, eye closure duration, yawns, and pose.

        Args:
            frame: BGR image from webcam stream.

        Returns:
            FaceMeshResult object with complete metrics.
        """
        now = time.time()
        annotated = frame.copy()
        h, w, _ = frame.shape
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_frame)

        if not results.multi_face_landmarks:
            # Face lost - reset eye closure timer
            self.eye_closed_start_time = None
            return FaceMeshResult(face_detected=False, annotated_frame=annotated)

        landmarks_raw = results.multi_face_landmarks[0].landmark
        landmarks_np = np.array([(lm.x * w, lm.y * h) for lm.x in landmarks_raw for lm in [lm]])
        
        # Calculate EAR & MAR
        ear_l = self._calculate_ear(landmarks_np, LEFT_EYE_LANDMARKS)
        ear_r = self._calculate_ear(landmarks_np, RIGHT_EYE_LANDMARKS)
        ear_avg = (ear_l + ear_r) / 2.0
        mar = self._calculate_mar(landmarks_np)

        # Eye closure duration and blink tracking
        eye_closure_ms = 0.0
        if ear_avg < settings.EAR_THRESHOLD:
            if self.eye_closed_start_time is None:
                self.eye_closed_start_time = now
            eye_closure_ms = (now - self.eye_closed_start_time) * 1000.0
        else:
            if self.eye_closed_start_time is not None:
                duration = now - self.eye_closed_start_time
                if 0.1 <= duration <= 0.4:
                    self.blink_timestamps.append(now)
                self.eye_closed_start_time = None

        # Clean old blink history (> 60s)
        self.blink_timestamps = [t for t in self.blink_timestamps if now - t <= 60.0]

        # Yawn tracking
        if mar > settings.MAR_THRESHOLD:
            self.yawn_frame_counter += 1
            if self.yawn_frame_counter >= settings.YAWN_MIN_DURATION_FRAMES and not self.is_currently_yawning:
                self.is_currently_yawning = True
                self.yawn_timestamps.append(now)
        else:
            self.yawn_frame_counter = 0
            self.is_currently_yawning = False

        # Clean old yawn history (> 5 min / 300s)
        self.yawn_timestamps = [t for t in self.yawn_timestamps if now - t <= 300.0]

        # Head Pose & Gaze
        head_pose, gaze = self._estimate_head_pose(landmarks_np, (h, w))

        # Calculate Attention Score (0-100)
        attention = 100.0
        if gaze != "road":
            attention -= 35.0
        if eye_closure_ms > 400.0:
            attention -= min(50.0, (eye_closure_ms - 400.0) / 20.0)
        if len(self.yawn_timestamps) > 0:
            attention -= min(25.0, len(self.yawn_timestamps) * 10.0)

        attention = max(0.0, min(100.0, attention))

        # Draw Mesh Annotation Overlay
        for idx in LEFT_EYE_LANDMARKS + RIGHT_EYE_LANDMARKS + MOUTH_LANDMARKS:
            pt = (int(landmarks_np[idx][0]), int(landmarks_np[idx][1]))
            cv2.circle(annotated, pt, 2, (0, 217, 255), -1)

        return FaceMeshResult(
            ear_left=round(ear_l, 3),
            ear_right=round(ear_r, 3),
            ear_avg=round(ear_avg, 3),
            blink_count_last_60s=len(self.blink_timestamps),
            eye_closure_duration_ms=round(eye_closure_ms, 1),
            mar=round(mar, 3),
            is_yawning=self.is_currently_yawning,
            yawn_count_last_5min=len(self.yawn_timestamps),
            head_pose=head_pose,
            gaze_direction=gaze,
            attention_score=round(attention, 1),
            face_detected=True,
            annotated_frame=annotated
        )


# Module contract function
_face_analyzer_instance = FaceMeshAnalyzer()

def analyze_frame(frame: np.ndarray) -> FaceMeshResult:
    """Module contract function to analyze a frame using FaceMeshAnalyzer."""
    return _face_analyzer_instance.analyze_frame(frame)
