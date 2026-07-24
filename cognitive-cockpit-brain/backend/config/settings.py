"""Backend configuration settings for Cognitive Cockpit Brain v2.

All thresholds, risk weights, cadence intervals, camera indices, and file paths are defined here.
Zero hardcoded magic numbers in logic files.
"""

import os
from pathlib import Path


# ─── Camera & Pipeline Settings ─────────────────────────────────────────────
CAMERA_INDEX: int = int(os.getenv("CAMERA_INDEX", "0"))
TARGET_FPS: float = 15.0
MIN_FPS_THRESHOLD: float = 8.0

# ─── Model Cadence Intervals ─────────────────────────────────────────────────
MEDIAPIPE_FRAME_INTERVAL: int = 1       # Every frame
YOLO_FRAME_INTERVAL: int = 3            # Every 3rd frame
HANDS_FRAME_INTERVAL: int = 2           # Every 2nd frame
FACE_RECOGNITION_INTERVAL: int = 15     # ~ Every 1 s at 15 FPS
DEEPFACE_FRAME_INTERVAL: int = 15       # ~ Every 1 s at 15 FPS
DEEPFACE_ADAPTIVE_INTERVAL: int = 30    # Fallback under heavy CPU load

# ─── Fatigue & Face Thresholds ───────────────────────────────────────────────
EAR_THRESHOLD: float = 0.21              # Eye Aspect Ratio drowsy boundary
EYE_CLOSURE_DROWSY_MS: float = 800.0    # Sustained closure → drowsiness

# YawnStateMachine — hysteresis thresholds (replaces MAR_THRESHOLD / YAWN_MIN_DURATION_FRAMES)
YAWN_MAR_ENTER: float = 0.60            # MAR must reach this to open a candidate window
YAWN_MAR_EXIT: float  = 0.50            # MAR must drop below this to close mouth
YAWN_CONFIRM_DURATION_S: float = 0.50   # Mouth must stay open ≥ 0.5s to confirm yawn
YAWN_CLOSE_CONFIRM_S: float    = 0.30   # Mouth must stay closed ≥ 0.3s to end yawn
YAWN_COOLDOWN_S: float         = 1.50   # Ignore MAR for 1.5s after each yawn

# FatigueScorer EMA settings
FATIGUE_EMA_ALPHA: float          = 0.15   # EMA weight for current sample
FATIGUE_ALERT_THRESHOLD: float    = 60.0   # Smoothed score → fatigue_detected event
FATIGUE_RECOVERY_THRESHOLD: float = 30.0   # Score must stay below this for recovery
FATIGUE_RECOVERY_DURATION_S: float = 5.0   # Seconds below recovery_threshold to rearm


# ─── Paths ───────────────────────────────────────────────────────────────────
BASE_DIR: Path = Path(__file__).resolve().parent.parent
PROFILES_DIR: Path = BASE_DIR / "profiles"
ENROLLED_FACES_DIR: Path = PROFILES_DIR / "enrolled_faces"
PROFILES_FILE: Path = PROFILES_DIR / "profiles.json"
LOGS_DIR: Path = BASE_DIR.parent / "logs"
VOSK_MODEL_PATH: Path = BASE_DIR / "models" / "vosk-model-small-en-us-0.15"

# ─── Voice & Alerts ──────────────────────────────────────────────────────────
ENABLE_TTS: bool = os.getenv("ENABLE_TTS", "true").lower() == "true"
TTS_COOLDOWN_SECONDS: float = 5.0


# ─── Risk Weighting Matrix (Section 8) ───────────────────────────────────────
RISK_WEIGHTS: dict[str, float] = {
    "fatigue": 0.35,
    "distraction": 0.30,
    "emotion_stress": 0.20,
    "phone_usage": 0.15,
}

# ─── Risk Threshold Boundaries (Section 8) ───────────────────────────────────
RISK_THRESHOLDS: dict[str, tuple[float, float]] = {
    "LOW": (0.0, 30.0),
    "MODERATE": (30.0, 55.0),
    "HIGH": (55.0, 80.0),
    "CRITICAL": (80.0, 100.0),
}


# Compatibility shim used by modules that import `settings.*`
class _Settings:
    CAMERA_INDEX = CAMERA_INDEX
    TARGET_FPS = TARGET_FPS
    MIN_FPS_THRESHOLD = MIN_FPS_THRESHOLD
    MEDIAPIPE_FRAME_INTERVAL = MEDIAPIPE_FRAME_INTERVAL
    YOLO_FRAME_INTERVAL = YOLO_FRAME_INTERVAL
    HANDS_FRAME_INTERVAL = HANDS_FRAME_INTERVAL
    FACE_RECOGNITION_INTERVAL = FACE_RECOGNITION_INTERVAL
    DEEPFACE_FRAME_INTERVAL = DEEPFACE_FRAME_INTERVAL
    DEEPFACE_ADAPTIVE_INTERVAL = DEEPFACE_ADAPTIVE_INTERVAL
    EAR_THRESHOLD = EAR_THRESHOLD
    EYE_CLOSURE_DROWSY_MS = EYE_CLOSURE_DROWSY_MS
    YAWN_MAR_ENTER = YAWN_MAR_ENTER
    YAWN_MAR_EXIT  = YAWN_MAR_EXIT
    YAWN_CONFIRM_DURATION_S = YAWN_CONFIRM_DURATION_S
    YAWN_CLOSE_CONFIRM_S    = YAWN_CLOSE_CONFIRM_S
    YAWN_COOLDOWN_S         = YAWN_COOLDOWN_S
    FATIGUE_EMA_ALPHA           = FATIGUE_EMA_ALPHA
    FATIGUE_ALERT_THRESHOLD     = FATIGUE_ALERT_THRESHOLD
    FATIGUE_RECOVERY_THRESHOLD  = FATIGUE_RECOVERY_THRESHOLD
    FATIGUE_RECOVERY_DURATION_S = FATIGUE_RECOVERY_DURATION_S
    BASE_DIR = BASE_DIR
    PROFILES_DIR = PROFILES_DIR
    ENROLLED_FACES_DIR = ENROLLED_FACES_DIR
    PROFILES_FILE = PROFILES_FILE
    LOGS_DIR = LOGS_DIR
    VOSK_MODEL_PATH = VOSK_MODEL_PATH
    ENABLE_TTS = ENABLE_TTS
    TTS_COOLDOWN_SECONDS = TTS_COOLDOWN_SECONDS


settings = _Settings()
