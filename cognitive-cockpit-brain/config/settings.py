"""Configuration settings for Cognitive Cockpit Brain.

All thresholds, weights, frame skip rates, and system configurations are defined here.
Zero hardcoded magic numbers in logic files.
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment or defaults."""
    
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Camera & Pipeline Settings
    CAMERA_INDEX: int = 0
    TARGET_FPS: float = 15.0
    MIN_FPS_THRESHOLD: float = 8.0
    
    # Model Cadence / Frame Skipping
    MEDIAPIPE_FRAME_INTERVAL: int = 1     # Every frame
    YOLO_FRAME_INTERVAL: int = 3          # Every 3rd frame
    DEEPFACE_FRAME_INTERVAL: int = 10     # Every 10th frame
    DEEPFACE_ADAPTIVE_FRAME_INTERVAL: int = 20 # Fallback when FPS drops below threshold

    # Face Mesh & Fatigue Thresholds
    EAR_THRESHOLD: float = 0.21           # Eye Aspect Ratio threshold for closed eyes
    EYE_CLOSURE_DROWSY_MS: float = 800.0   # Eye closure > 800ms indicates microsleep / extreme drowsiness
    MAR_THRESHOLD: float = 0.60           # Mouth Aspect Ratio threshold for yawning
    YAWN_MIN_DURATION_FRAMES: int = 15    # Frames mouth must stay open to count as yawn
    ATTENTION_BASE_SCORE: float = 100.0   # Maximum attention score

    # Paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    ENROLLED_DRIVERS_DIR: Path = DATA_DIR / "enrolled_drivers"
    PROFILES_PATH: Path = DATA_DIR / "driver_profiles.json"
    LOGS_DIR: Path = BASE_DIR / "logs"

    # Voice Alert Settings
    ENABLE_TTS: bool = True
    TTS_COOLDOWN_SECONDS: float = 5.0      # Prevent repetitive audio alerts


# Fusion Risk Weights (Section 7)
RISK_WEIGHTS: dict[str, float] = {
    "fatigue": 0.35,
    "distraction": 0.30,
    "emotion_stress": 0.20,
    "phone_usage": 0.15,
}

# Risk Level Score Boundaries (Section 7)
RISK_THRESHOLDS: dict[str, tuple[float, float]] = {
    "LOW": (0.0, 30.0),
    "MODERATE": (30.0, 55.0),
    "HIGH": (55.0, 80.0),
    "CRITICAL": (80.0, 100.0),
}


# Automotive HMI Design System Tokens (Section 8)
UI_THEME: dict[str, str] = {
    "bg_color": "#0B0E14",
    "panel_bg": "#131826",
    "panel_border": "#1F2937",
    "primary_accent": "#00D9FF",
    "warning_accent": "#FFB020",
    "danger_accent": "#FF3B4E",
    "success_accent": "#2ED47A",
    "text_primary": "#F5F7FA",
    "text_secondary": "#8A94A6",
    "font_family_heading": "Inter, sans-serif",
    "font_family_mono": "JetBrains Mono, monospace",
    "card_border_radius": "12px",
}


settings = Settings()
