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
EAR_THRESHOLD: float = 0.21             # Eye Aspect Ratio drowsy boundary
EYE_CLOSURE_DROWSY_MS: float = 800.0    # Sustained closure → drowsiness
MAR_THRESHOLD: float = 0.60             # Mouth Aspect Ratio → yawn
YAWN_MIN_DURATION_FRAMES: int = 15      # Frames mouth must stay open to count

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
    MAR_THRESHOLD = MAR_THRESHOLD
    YAWN_MIN_DURATION_FRAMES = YAWN_MIN_DURATION_FRAMES
    BASE_DIR = BASE_DIR
    PROFILES_DIR = PROFILES_DIR
    ENROLLED_FACES_DIR = ENROLLED_FACES_DIR
    PROFILES_FILE = PROFILES_FILE
    LOGS_DIR = LOGS_DIR
    VOSK_MODEL_PATH = VOSK_MODEL_PATH
    ENABLE_TTS = ENABLE_TTS
    TTS_COOLDOWN_SECONDS = TTS_COOLDOWN_SECONDS


settings = _Settings()
