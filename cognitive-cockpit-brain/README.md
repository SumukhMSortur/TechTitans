# Cognitive Cockpit Brain — Stellantis Smart Cockpit Challenge

**A production-grade, real-time Driver Monitoring & Explainable AI safety prototype using only a laptop webcam.**

---

## Core Philosophy

> ❌ Bad: `"eyes closed"` / `"phone detected"`
> ✅ Good: `"Driver Pritam evaluated at CRITICAL risk because eye closure duration reached 920ms (exceeding 800ms safety threshold); yawn count reached 3 in the last 5 minutes; attention score fell to 35/100."`

Every decision the system makes ships with a full human-readable reasoning chain. A bare label with no explanation is treated as a bug, not a valid output.

---

## Architecture

```
Webcam
  │
  ▼
Threaded Camera Capture  (backend/cv_engine/camera_stream.py)
  │
  ├─▶ MediaPipe Face Mesh   (every frame)   → EAR, MAR, solvePnP head pose, gaze
  ├─▶ YOLOv8n Object Detect (every 3rd frame)  → phone / bottle / cup
  ├─▶ MediaPipe Hands        (every 2nd frame)  → gesture recognition
  ├─▶ face_recognition       (every ~1 s)     → biometric driver identity
  ├─▶ DeepFace               (every ~1 s)     → emotion + stress index
  └─▶ Vosk STT               (async thread)   → offline voice commands
  │
  ▼
Thread-Safe SharedDriverState  (Pydantic schema — backend/state.py)
  │
  ├─▶ RiskAnalyzer  →  DecisionEngine (reasoning-chain generator)
  ├─▶ NotificationManager  (hold / release / safety-bypass)
  ├─▶ VoiceAlertEngine     (pyttsx3 offline TTS)
  ├─▶ PersonalizationEngine (profile → greeting / theme / playlist / temp)
  └─▶ OccupantMonitor       (ignition-off left-behind alarm)
  │
  ▼
FastAPI WebSocket (ws://localhost:8000/ws)  ~12.5 Hz push
MJPEG Video Feed  (http://localhost:8000/video_feed)
  │
  ▼
React + Vite + TailwindCSS Dashboard  (http://localhost:3000)
  ├── VideoPanel        — live annotated camera feed
  ├── RiskGauge         — radial gauge, color-animated
  ├── ReasoningPanel    — hero explainable-AI sentence panel
  ├── ProfileCard       — personalized driver identity card
  ├── NotificationTray  — hold / bypass queue visualizer
  ├── SystemHealthBadge — FPS + performance mode indicator
  └── AlarmOverlay      — full-screen alarm on CRITICAL / drowsy
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Camera capture | OpenCV threaded reader |
| Face landmark | MediaPipe FaceMesh 468 pts + iris |
| Object detection | YOLOv8n pretrained COCO |
| Fatigue tracking | EAR / MAR / solvePnP head pose |
| Identity | face_recognition (dlib encodings) |
| Emotion/Stress | DeepFace + landmark fallback |
| Gesture | MediaPipe Hands |
| Voice commands | Vosk offline STT |
| Voice alerts | pyttsx3 offline TTS |
| Schema validation | Pydantic v2 |
| Backend API | FastAPI + WebSockets |
| Frontend | React 18 + Vite + TailwindCSS + Recharts |
| Logging | loguru |

---

## Quick Start

### 1 — Install backend dependencies

```bash
cd cognitive-cockpit-brain
pip install -r backend/requirements.txt
```

> **Note:** `face-recognition` requires `cmake` and `dlib`. On Windows, install Visual Studio Build Tools first.

### 2 — Install frontend dependencies

```bash
cd frontend
npm install
```

### 3 — Enroll at least one driver (required for identity matching)

```bash
python scripts/enroll_driver.py
```

Follow the prompts — press `SPACEBAR` five times to capture reference photos.

### 4 — Start the backend

```bash
# From the project root
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

### 5 — Start the frontend

```bash
cd frontend
npm run dev
# Open http://localhost:3000
```

---

## Driver Enrollment Details

The `scripts/enroll_driver.py` wizard:
1. Asks for a `driver_id` (e.g. `driver_1`), display name, playlist, and temperature preference.
2. Opens the webcam with an on-screen face-guide rectangle.
3. Captures **5 reference photos** when you press `SPACEBAR`.
4. Saves images to `backend/profiles/enrolled_faces/<driver_id>/`.
5. Automatically updates `backend/profiles/profiles.json`.

Restart the backend server after enrollment so `face_recognition` re-indexes the database.

---

## Risk Weight Configuration

All weights and thresholds live in `backend/config/settings.py` — zero magic numbers in logic files:

```python
RISK_WEIGHTS = {
    "fatigue": 0.35,        # Eye closure duration + yawn frequency
    "distraction": 0.30,    # Off-road gaze + head pose + phone proximity
    "emotion_stress": 0.20, # DeepFace stress index (angry/fear weighted)
    "phone_usage": 0.15,    # Phone in-hand detection
}

RISK_THRESHOLDS = {
    "LOW":      (0, 30),
    "MODERATE": (30, 55),
    "HIGH":     (55, 80),
    "CRITICAL": (80, 100),
}
```

Judges can see and tune these live — every number has a name.

---

## Safety Logic (Rubric: 25%)

| Scenario | Trigger | Outcome |
|---|---|---|
| Eye closure ≥ 800 ms | `EYE_CLOSURE_DROWSY_MS` | Risk → CRITICAL, voice alarm, full-screen overlay |
| Phone in hand + off-road gaze | YOLO + FaceMesh combo | Risk forced ≥ 88/100, notification hold |
| Normal notifications when distracted | `distracted=True` | `held=True` in notification tray |
| Safety notification when distracted | `priority="safety"` | Always `bypassed_hold=True`, delivered instantly |
| Voice/gesture while looking away | `gaze != "road"` | `input_gated=True`, command silently dropped |
| Face detected 10 s after ignition OFF | OccupantMonitor | `occupant_left_behind=True`, alarm overlay |

All six paths are tested in `tests/test_notification_bypass.py` and `tests/test_decision_engine.py`.

---

## Running Tests

```bash
# From project root
python -m pytest tests/ -v
```

---

## Known Limitations

1. **Lighting sensitivity**: MediaPipe EAR accuracy degrades in very low ambient light. Tune `EAR_THRESHOLD` (default `0.21`) in `settings.py` for the actual demo room before presenting.
2. **dlib / face_recognition on Windows**: Building `dlib` requires Visual Studio C++ Build Tools. Pre-built wheels are available for Python 3.8–3.11 via `pip install dlib==19.24.2` before `face_recognition`.
3. **DeepFace startup latency**: First-call model download (~300 MB) happens at runtime. Pre-download by running `python -c "from deepface import DeepFace; DeepFace.build_model('Emotion')"` before the demo.
4. **Vosk STT**: Requires the `vosk-model-small-en-us-0.15` model folder placed at `backend/models/`. Download from [alphacephei.com/vosk/models](https://alphacephei.com/vosk/models). Without it, voice commands degrade to mock mode gracefully.
5. **CPU-only performance**: On systems below i5 / 8 GB RAM, DeepFace may run slower than once-per-second. The adaptive frame-skip (`DEEPFACE_ADAPTIVE_INTERVAL=30`) kicks in automatically and is visibly flagged in the `SystemHealthBadge`.
6. **No GPU requirement**: The pipeline is CPU-fallback-first by design. GPU (CUDA) is automatically used by YOLO if PyTorch detects it, but never required.

---

## Project Structure

```
cognitive-cockpit-brain/
├── backend/
│   ├── config/settings.py          ← All thresholds, weights, paths
│   ├── main.py                     ← FastAPI app + WebSocket + MJPEG
│   ├── state.py                    ← Pydantic SharedDriverState schema
│   ├── cv_engine/                  ← Vision modules
│   ├── core/                       ← Decision, Risk, Notifications
│   ├── voice_alert/tts.py          ← pyttsx3 offline TTS
│   └── profiles/                   ← Enrolled faces + profiles.json
├── frontend/
│   ├── src/theme.js                ← Design token single source of truth
│   ├── src/hooks/useWebSocket.js   ← Live telemetry stream hook
│   └── src/components/             ← All UI components
├── scripts/enroll_driver.py        ← Driver enrollment CLI
├── tests/                          ← pytest unit tests
├── demo/demo_script.md             ← 3-min judging runbook
└── logs/                           ← loguru structured log output
```
