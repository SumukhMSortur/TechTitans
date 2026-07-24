"""Main Orchestrator pipeline.

Threads camera capture and executes cadenced vision models (MediaPipe=Every frame, YOLO=3rd frame, DeepFace=10th frame),
updates Pydantic DriverState single-source-of-truth object, calls DecisionEngine, triggers VoiceAlerts,
and applies dynamic adaptive frame-skipping if pipeline FPS drops below threshold.
"""

import threading
import time
from typing import Optional
import cv2
import numpy as np
from loguru import logger

from config.settings import settings
from src.core.decision_engine import DecisionEngine, DecisionResult
from src.core.driver_state import DriverState
from src.core.notification_manager import AutomotiveNotification, NotificationManager
from src.core.personalization_engine import PersonalizationEngine
from src.vision.camera_stream import CameraStream
from src.vision.emotion_identity import EmotionIdentityAnalyzer, EmotionIdentityResult
from src.vision.face_mesh_analyzer import FaceMeshAnalyzer, FaceMeshResult
from src.vision.object_detector import DetectedObject, ObjectDetector
from src.voice.voice_alert import VoiceAlertEngine


class PipelineOrchestrator:
    """Master orchestrator pipeline for real-time driver state evaluation."""

    def __init__(self, camera_index: int = settings.CAMERA_INDEX) -> None:
        """Initialize all vision engines, decision models, and state buffers."""
        logger.info("Initializing Cognitive Cockpit Brain Pipeline Orchestrator...")
        
        # Vision Modules
        self.camera_stream = CameraStream(camera_index=camera_index)
        self.face_analyzer = FaceMeshAnalyzer()
        self.object_detector = ObjectDetector()
        self.emotion_identity_analyzer = EmotionIdentityAnalyzer()

        # Core Decision & Service Engines
        self.decision_engine = DecisionEngine()
        self.notification_manager = NotificationManager()
        self.personalization_engine = PersonalizationEngine()
        self.voice_engine = VoiceAlertEngine()

        # State Buffers & FPS Tracking
        self.current_state: DriverState = DriverState()
        self.latest_frame: Optional[np.ndarray] = None
        self.annotated_frame: Optional[np.ndarray] = None

        # Cadence Tracking Counters
        self.frame_counter: int = 0
        self.deepface_interval: int = settings.DEEPFACE_FRAME_INTERVAL
        self.fps: float = 15.0
        self.fps_history: list[float] = []

        # Thread Control
        self.running: bool = False
        self.lock: threading.Lock = threading.Lock()
        self.thread: Optional[threading.Thread] = None

        # Cached Last Known Model Outputs (Section 5 requirement)
        self._last_face_res: FaceMeshResult = FaceMeshResult()
        self._last_objects: list[DetectedObject] = []
        self._last_emotion_res: EmotionIdentityResult = EmotionIdentityResult()
        self._last_updated: dict[str, float] = {}

    def start(self) -> "PipelineOrchestrator":
        """Start camera stream and background processing thread."""
        self.camera_stream.start()
        self.running = True
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        logger.info("Pipeline Orchestrator main execution loop running.")
        return self

    def _run_loop(self) -> None:
        """Main processing loop executing cadenced vision models and fusion."""
        last_frame_time = time.time()

        while self.running:
            try:
                loop_start = time.time()
                ret, frame = self.camera_stream.read()

                if not ret or frame is None:
                    time.sleep(0.01)
                    continue

                self.frame_counter += 1
                now = time.time()

                # --- MODEL TIER 1: MediaPipe Face Mesh (EVERY FRAME) ---
                face_res = self.face_analyzer.analyze_frame(frame)
                self._last_face_res = face_res
                self._last_updated["face_mesh"] = now

                # --- MODEL TIER 2: YOLOv8n Object Detector (EVERY 3RD FRAME) ---
                if self.frame_counter % settings.YOLO_FRAME_INTERVAL == 0:
                    objects = self.object_detector.detect_objects(frame)
                    self._last_objects = objects
                    self._last_updated["object_detector"] = now

                # --- MODEL TIER 3: DeepFace Emotion & Identity (EVERY 10TH / 20TH FRAME) ---
                if self.frame_counter % self.deepface_interval == 0:
                    emotion_res = self.emotion_identity_analyzer.analyze_emotion_and_identity(frame)
                    self._last_emotion_res = emotion_res
                    self._last_updated["emotion_identity"] = now

                # --- DRIVER PERSONALIZATION LOOKUP ---
                profile = self.personalization_engine.get_profile(self._last_emotion_res.driver_id)

                # --- OBJECT DETECTION DISTRACTION FLAGS ---
                phone_detected = any(obj.label == "cell phone" for obj in self._last_objects)
                phone_near_hand = any(obj.label == "cell phone" and obj.near_hand_region for obj in self._last_objects)

                # --- BUILD COMPOSITE DRIVER STATE OBJECT ---
                temp_state = DriverState(
                    timestamp=time.time(),
                    driver_id=self._last_emotion_res.driver_id,
                    driver_name=profile.name,
                    emotion=self._last_emotion_res.dominant_emotion,
                    stress_level=self._last_emotion_res.stress_estimate,
                    attention_score=self._last_face_res.attention_score,
                    fatigue_score=0.0, # Will be set by decision engine evaluation
                    eye_closure_duration_ms=self._last_face_res.eye_closure_duration_ms,
                    yawn_count_last_5min=self._last_face_res.yawn_count_last_5min,
                    gaze_direction=self._last_face_res.gaze_direction,
                    head_pose=self._last_face_res.head_pose,
                    phone_detected=phone_detected,
                    phone_near_hand=phone_near_hand,
                    fps=self.fps,
                    last_updated=self._last_updated.copy()
                )

                # --- DECISION ENGINE FUSION ---
                decision: DecisionResult = self.decision_engine.evaluate(temp_state)

                # Update final DriverState fields
                temp_state.risk_level = decision.risk_level
                temp_state.risk_score = decision.risk_score
                temp_state.reasoning = decision.reasoning
                temp_state.recommendation = decision.recommendation
                temp_state.notification_action = decision.notification_action

                # --- TRIGGER VOICE ALERTS ON HIGH/CRITICAL RISK ---
                if decision.risk_level in ["HIGH", "CRITICAL"]:
                    alert_text = f"Warning. Driver risk is {decision.risk_level}. Please focus on the road."
                    self.voice_engine.speak(alert_text, force=(decision.risk_level == "CRITICAL"))

                # --- ANNOTATE WEBCAM FRAME FOR DASHBOARD DISPLAY ---
                annotated = self._draw_frame_overlays(
                    frame=face_res.annotated_frame if face_res.annotated_frame is not None else frame,
                    face_res=self._last_face_res,
                    objects=self._last_objects,
                    state=temp_state
                )

                with self.lock:
                    self.current_state = temp_state
                    self.latest_frame = frame.copy()
                    self.annotated_frame = annotated.copy()

                # --- FPS CALCULATION & CONTINGENCY ADAPTIVE FRAME SKIPPING ---
                elapsed = time.time() - loop_start
                current_fps = 1.0 / max(elapsed, 0.001)
                self.fps_history.append(current_fps)
                if len(self.fps_history) > 30:
                    self.fps_history.pop(0)

                self.fps = round(sum(self.fps_history) / len(self.fps_history), 1)

                # Adaptive frame skipping if FPS drops below threshold (Section 9)
                if self.fps < settings.MIN_FPS_THRESHOLD:
                    self.deepface_interval = settings.DEEPFACE_ADAPTIVE_FRAME_INTERVAL
                else:
                    self.deepface_interval = settings.DEEPFACE_FRAME_INTERVAL

            except Exception as e:
                logger.error(f"Top-level exception in Orchestrator loop caught: {e}")
                time.sleep(0.05)

    def _draw_frame_overlays(
        self,
        frame: np.ndarray,
        face_res: FaceMeshResult,
        objects: list[DetectedObject],
        state: DriverState
    ) -> np.ndarray:
        """Draw bounding boxes and telemetry HUD directly on the webcam frame."""
        canvas = frame.copy()

        # Draw YOLO Object Bounding Boxes
        for obj in objects:
            x1, y1, x2, y2 = obj.bbox
            color = (0, 59, 255) if obj.near_hand_region else (0, 217, 255)
            cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)
            cv2.putText(
                canvas,
                f"{obj.label} ({int(obj.confidence*100)}%)",
                (x1, max(y1 - 8, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2
            )

        # Draw HUD Banners
        cv2.rectangle(canvas, (0, 0), (640, 45), (11, 14, 20), -1)
        risk_color = (46, 212, 122) # Green
        if state.risk_level == "MODERATE":
            risk_color = (32, 176, 255) # Amber
        elif state.risk_level in ["HIGH", "CRITICAL"]:
            risk_color = (78, 59, 255) # Red

        cv2.putText(
            canvas,
            f"DRIVER: {state.driver_name.upper()} | RISK: {state.risk_level}",
            (15, 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            risk_color,
            2
        )
        cv2.putText(
            canvas,
            f"FPS: {state.fps}",
            (540, 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (245, 247, 250),
            1
        )

        return canvas

    def get_latest_data(self) -> tuple[DriverState, Optional[np.ndarray], Optional[np.ndarray]]:
        """Get latest DriverState, raw frame, and annotated frame safely."""
        with self.lock:
            return self.current_state, self.latest_frame, self.annotated_frame

    def stop(self) -> None:
        """Stop orchestrator loop and background threads."""
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        self.camera_stream.stop()
        self.voice_engine.stop()
        logger.info("Pipeline Orchestrator safely stopped.")
