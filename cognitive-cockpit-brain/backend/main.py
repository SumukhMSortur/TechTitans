"""FastAPI Backend Server for Cognitive Cockpit Brain v2.

Hosts WebSocket endpoint `/ws` streaming Section 4 JSON contract at 10-15Hz,
MJPEG camera video stream at `/video_feed`, and control REST endpoints.
"""

import os

# ── Protobuf ↔ MediaPipe compatibility monkeypatches ────────────────────────
# mediapipe 0.10.x was built against protobuf 3.x API. TensorFlow 2.21 ships
# protobuf 4+/6+ which removed FieldDescriptor.label and SymbolDatabase.GetPrototype.
# These patches shim those APIs back in so both packages can coexist.
try:
    import google.protobuf.descriptor as _desc
    from google.protobuf import symbol_database as _sym_db
    _db = _sym_db.Default()
    if not hasattr(_db, 'GetPrototype'):
        import types as _types
        def _get_proto(self, descriptor):
            return self._classes.get(descriptor)
        _db.GetPrototype = _types.MethodType(_get_proto, _db)
    from google.protobuf import message_factory as _mf
    if not hasattr(_mf, 'MessageFactory'):
        class _MockMF:
            def GetPrototype(self, desc): return None
        _mf.MessageFactory = _MockMF
except Exception as _patch_err:
    print(f"[WARN] protobuf patch failed: {_patch_err}")
# ─────────────────────────────────────────────────────────────────────────────

import asyncio
import threading
import time
from typing import Optional
import cv2
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from loguru import logger

from backend.config.settings import settings
from backend.core.alert_manager import AlertManager
from backend.core.decision_engine import DecisionEngine
from backend.core.event_bus import bus as event_bus
from backend.core.fatigue_scorer import FatigueScorer
from backend.core.notification_manager import NotificationManager
from backend.core.occupant_monitor import OccupantMonitor
from backend.core.personalization_engine import PersonalizationEngine
from backend.core.risk_analyzer import RiskAnalyzer
from backend.cv_engine.camera_stream import CameraStream
from backend.cv_engine.distraction import DistractionTracker
from backend.cv_engine.drowsiness import DrowsinessTracker
from backend.cv_engine.emotion import EmotionAnalyzer
from backend.cv_engine.face_mesh import FaceMeshTracker
from backend.cv_engine.gesture import HandGestureDetector
from backend.cv_engine.object_detector import CockpitObjectDetector
from backend.cv_engine.phone_state_machine import PhoneDistractionStateMachine
from backend.cv_engine.recognition import FaceIdentityRecognizer
from backend.cv_engine.voice import OfflineVoiceListener
from backend.cv_engine.yolo_phone import YoloPhoneDetector
from backend.state import (
    AlertEventState,
    EmotionState,
    NotificationItem,
    ObjectsState,
    ScoresState,
    SharedDriverState,
    SystemHealthState,
    ThreadSafeDriverState,
    VisionState,
)
from backend.voice_alert.tts import speak

app = FastAPI(title="Cognitive Cockpit Brain API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global State & Engines
state_manager = ThreadSafeDriverState()
camera_stream = CameraStream().start()

face_mesh_tracker = FaceMeshTracker()
drowsiness_tracker = DrowsinessTracker()
distraction_tracker = DistractionTracker()
object_detector = CockpitObjectDetector()
yolo_phone_detector = YoloPhoneDetector(
    object_detector=object_detector,
    confirm_duration_s=0.8,
    clear_duration_s=1.0,
    cooldown_duration_s=3.0,
)
identity_recognizer = FaceIdentityRecognizer()
emotion_analyzer = EmotionAnalyzer()
gesture_detector = HandGestureDetector()
voice_listener = OfflineVoiceListener().start()

decision_engine = DecisionEngine()
notification_manager = NotificationManager()
personalization_engine = PersonalizationEngine()
occupant_monitor = OccupantMonitor()

# ── Event-driven fatigue pipeline ────────────────────────────────────────────
fatigue_scorer = FatigueScorer(
    alpha=0.15,
    alert_threshold=60.0,
    recovery_threshold=30.0,
    recovery_duration_s=5.0,
)
alert_manager = AlertManager(
    event_bus=event_bus,
    speak_fn=speak,
    max_repetitions=3,
    repeat_interval_s=4.0,
)

# Cadence Counters & Image Buffers
frame_counter = 0
fps_history = []
current_fps = 15.0
latest_annotated_frame: Optional[np.ndarray] = None
frame_lock = threading.Lock()

# Cached Model Outputs
_cached_driver_id = "unknown_driver"
_cached_matched = False
_cached_emotion = EmotionState()
_cached_objects = ObjectsState()
_cached_notifications = [
    NotificationItem(id=1, text="Incoming phone call: Mom", priority="normal", held=False),
    NotificationItem(id=2, text="Low tire pressure: Rear Right", priority="safety", held=False, bypassed_hold=True)
]


def background_orchestrator_loop():
    """Background processing loop running vision pipelines and updating state."""
    global frame_counter, current_fps, latest_annotated_frame
    global _cached_driver_id, _cached_matched, _cached_emotion, _cached_objects

    logger.info("Background orchestrator processing thread started.")

    while True:
        try:
            loop_start = time.time()
            ret, frame = camera_stream.read()

            if not ret or frame is None:
                time.sleep(0.01)
                continue

            frame_counter += 1
            now = time.time()

            # --- TIER 1: Face Mesh (Every Frame) ---
            mesh_out = face_mesh_tracker.process_frame(frame)
            prev_yawn_count = drowsiness_tracker.yawn_count
            ear_ms, blinks_60s, yawns_5m, is_drowsy = drowsiness_tracker.update(
                ear=mesh_out.ear,
                mar=mesh_out.mar,
                face_detected=mesh_out.face_detected
            )

            # Publish yawn_completed edge event (fires once per physical yawn)
            if drowsiness_tracker.yawn_count > prev_yawn_count:
                event_bus.publish("yawn_completed", {
                    "driver_id": _cached_driver_id,
                    "yawn_count": yawns_5m,
                })

            # EMA-smoothed fatigue score + event dispatch
            is_yawning_now = (drowsiness_tracker.yawn_state == "YAWNING")
            fat_ema, fatigue_events = fatigue_scorer.update(
                eye_closure_duration_ms=ear_ms,
                head_pose=mesh_out.head_pose,
                is_yawning=is_yawning_now,
                phone_near_hand=_cached_objects.phone_near_hand,
                gaze_direction=mesh_out.gaze_direction,
                now=now,
            )
            for evt in fatigue_events:
                event_bus.publish(evt, {
                    "driver_id": _cached_driver_id,
                    "fatigue_score": fat_ema,
                    "message": f"Warning. {_cached_driver_id} is showing signs of fatigue. Please take a break.",
                })

            # Drive alert repetition scheduling (cheap — no I/O)
            alert_manager.tick()

            # --- TIER 2: Hands Gesture (Every 2nd Frame) ---
            gesture_name = None
            if frame_counter % settings.HANDS_FRAME_INTERVAL == 0:
                gesture_name, _ = gesture_detector.detect_gesture(frame)

            # --- TIER 3: YOLO Object Detection & Phone Anti-Flicker State Machine ---
            run_yolo = (frame_counter % settings.YOLO_FRAME_INTERVAL == 0)
            yolo_out, is_phone_active, phone_events = yolo_phone_detector.process_frame(
                frame=frame,
                run_inference=run_yolo,
                now=now,
            )
            _cached_objects = ObjectsState(
                phone_detected=yolo_out.phone_detected,
                phone_near_hand=yolo_out.phone_near_hand,
                bottle_detected=yolo_out.bottle_detected,
            )
            for evt in phone_events:
                event_bus.publish(evt, {
                    "driver_id": _cached_driver_id,
                    "score": fat_ema,
                    "message": f"Warning. {_cached_driver_id} is using a mobile phone while driving. Please keep hands on the wheel.",
                })

            # --- TIER 4: Identity & Emotion (Every 15th Frame ~1s) ---
            if frame_counter % settings.FACE_RECOGNITION_INTERVAL == 0:
                driver_id, matched = identity_recognizer.identify_driver(frame)
                _cached_driver_id = driver_id
                _cached_matched = matched

                emo_out = emotion_analyzer.analyze(frame, mesh_out.landmarks_np)
                _cached_emotion = EmotionState(
                    label=emo_out.label,
                    stress_estimate=emo_out.stress_estimate,
                    confidence=emo_out.confidence
                )

            # --- DISTRACTION CHECK & INPUT GATING ---
            is_distracted = distraction_tracker.is_distracted(
                gaze_direction=mesh_out.gaze_direction,
                head_pose=mesh_out.head_pose,
                phone_near_hand=_cached_objects.phone_near_hand
            )

            # Input Gating Rule: Ignore voice/gesture when driver is distracted
            voice_cmd = voice_listener.consume_command()
            input_gated = False
            if is_distracted and (voice_cmd or gesture_name):
                input_gated = True
                logger.info(f"INPUT GATED: Ignored input ({voice_cmd or gesture_name}) because eyes are off the road!")
                voice_cmd = None
                gesture_name = None

            # --- CALCULATE SCORES ---
            att_score, fat_score, dist_score = RiskAnalyzer.calculate_scores(
                eye_closure_duration_ms=ear_ms,
                yawn_count_5m=yawns_5m,
                blink_count_60s=blinks_60s,
                gaze_direction=mesh_out.gaze_direction,
                head_pose=mesh_out.head_pose,
                stress_estimate=_cached_emotion.stress_estimate,
                phone_detected=_cached_objects.phone_detected,
                phone_near_hand=_cached_objects.phone_near_hand
            )

            # --- PROFILE LOOKUP ---
            profile_state = personalization_engine.get_profile(_cached_driver_id)

            # --- BUILD TEMP STATE FOR DECISION EVALUATION ---
            vision_state = VisionState(
                ear=mesh_out.ear,
                mar=mesh_out.mar,
                head_pose=mesh_out.head_pose,
                gaze_direction=mesh_out.gaze_direction,
                eye_closure_duration_ms=ear_ms,
                blink_count_last_60s=blinks_60s,
                yawn_count_last_5min=yawns_5m
            )

            scores_state = ScoresState(
                attention_score=att_score,
                fatigue_score=fat_score,
                distraction_score=dist_score
            )

            temp_state = SharedDriverState(
                timestamp=now,
                profile=profile_state,
                vision=vision_state,
                objects=_cached_objects,
                emotion=_cached_emotion,
                scores=scores_state,
                drowsy=is_drowsy,
                distracted=is_distracted,
                active_alert=alert_manager.current_alert,
                voice_command=voice_cmd,
                gesture=gesture_name,
                input_gated=input_gated
            )

            # --- DECISION ENGINE EVALUATION ---
            decision = decision_engine.evaluate(temp_state)
            temp_state.scores.risk_level = decision.risk_level
            temp_state.reasoning = decision.reasoning
            temp_state.recommendation = decision.recommendation

            # --- NOTIFICATION MANAGEMENT ---
            temp_state.notifications = notification_manager.evaluate_notifications(
                _cached_notifications, temp_state
            )

            # --- OCCUPANT LEFT BEHIND ---
            temp_state.occupant_left_behind = occupant_monitor.check(mesh_out.face_detected)

            # --- SYSTEM HEALTH & FPS ---
            elapsed = time.time() - loop_start
            fps = 1.0 / max(elapsed, 0.001)
            fps_history.append(fps)
            if len(fps_history) > 30: fps_history.pop(0)
            current_fps = round(sum(fps_history) / len(fps_history), 1)

            temp_state.system_health = SystemHealthState(
                fps=current_fps,
                performance_mode=(current_fps < settings.MIN_FPS_THRESHOLD),
                modules_degraded=[] if _cached_emotion.confidence > 0 else ["emotion_degraded"]
            )

            # --- TRIGGER VOICE ALERTS ON CRITICAL (non-fatigue path) ---
            # Fatigue-specific alerts are handled by AlertManager (event-driven, 3-rep cap).
            # Only non-fatigue CRITICAL alerts (e.g. phone + distraction) speak here.
            if decision.risk_level == "CRITICAL" and not is_drowsy:
                speak(f"Warning. Driver risk level is CRITICAL.", force=True)

            # Save state
            state_manager.update_state(temp_state)

            # Save annotated frame for MJPEG stream
            with frame_lock:
                latest_annotated_frame = mesh_out.annotated_frame if mesh_out.annotated_frame is not None else frame.copy()

            time.sleep(0.01)

        except Exception as e:
            logger.error(f"Error in main orchestrator loop: {e}")
            time.sleep(0.05)


# Start Orchestrator Thread
orch_thread = threading.Thread(target=background_orchestrator_loop, daemon=True)
orch_thread.start()


@app.get("/")
def read_root():
    return {"status": "active", "service": "Cognitive Cockpit Brain API v2"}


@app.get("/state")
def get_current_state():
    return state_manager.to_dict()


@app.post("/trigger_notification")
def trigger_notification(text: str, priority: str = "normal"):
    """Trigger a sample notification for live judging demonstration."""
    notif_id = len(_cached_notifications) + 1
    new_notif = NotificationItem(id=notif_id, text=text, priority=priority)
    _cached_notifications.append(new_notif)
    return {"status": "success", "notification": new_notif}


@app.post("/set_ignition")
def set_ignition(status: bool):
    """Set ignition status for occupant left behind demo (status=false triggers timeout)."""
    occupant_monitor.set_ignition(status)
    return {"status": "success", "ignition_on": status}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Streams Section 4 JSON state object at 10-15Hz."""
    await websocket.accept()
    logger.info("WebSocket client connected to cockpit telemetry feed.")
    try:
        while True:
            state_dict = state_manager.to_dict()
            await websocket.send_json(state_dict)
            await asyncio.sleep(0.08) # ~12.5 Hz push rate
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected.")
    except Exception as e:
        logger.error(f"WebSocket exception: {e}")


def generate_mjpeg_frames():
    """Generator for MJPEG camera stream."""
    global latest_annotated_frame
    while True:
        with frame_lock:
            if latest_annotated_frame is None:
                time.sleep(0.03)
                continue
            ret, buffer = cv2.imencode('.jpg', latest_annotated_frame)
            if not ret:
                continue
            frame_bytes = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        time.sleep(0.04)


@app.get("/video_feed")
def video_feed():
    """MJPEG stream endpoint for live camera feed."""
    return StreamingResponse(generate_mjpeg_frames(), media_type="multipart/x-mixed-replace; boundary=frame")
