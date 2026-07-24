# 3-Minute Live Judging Presentation Runbook — Cognitive Cockpit Brain

This runbook guides the team through presenting the prototype to judges for the **Stellantis Smart Cockpit Challenge**.

---

## 🕒 Minute 0:00 – 0:45 | Overview & Biometric Personalization

- **Presenter 1 (Narrator)**:
  > *"Welcome judges. We built 'Cognitive Cockpit Brain' — a real-time driver monitoring and explainable safety HMI system running locally on a standard laptop webcam with zero internet dependency."*
- **Live Action**:
  - Show the dark OEM cockpit dashboard (`http://localhost:3000`).
  - Position narrator in front of camera. DeepFace / `face_recognition` identifies driver as **Pritam**.
  - Show **Profile Card**: automatically loads 22°C climate preference, Synthwave playlist, and 3-line driving history.
- **Rubric Point Addressed**: **Personalization & UX (20%)**.

---

## 🕒 Minute 0:45 – 1:45 | Explainable AI & Safety Logic

- **Presenter 1 (Narrator)**:
  > *"Unlike traditional systems that output raw booleans like 'eyes closed', our Decision Engine produces natural language explanations for every state."*
- **Live Action**:
  - Presenter 2 closes eyes for > 800ms.
  - **Reasoning Panel** updates live with:
    > *"Driver Pritam evaluated at CRITICAL risk because eye closure duration reached 920ms (exceeding 800ms threshold). Attention score fell to 35/100."*
  - **Full-Screen Alarm Overlay** flashes red with offline audio voice alert (`pyttsx3`).
- **Rubric Point Addressed**: **Safety Logic & AI Reasoning (25%)**.

---

## 🕒 Minute 1:45 – 2:30 | Distraction, Phone Detection & Safety Bypass

- **Live Action**:
  - Presenter 2 holds up cell phone while looking away from the road (left/right gaze).
  - **Distraction Tracker** flags off-road gaze + phone in hand.
  - Trigger a normal notification ("Incoming call") → marked **HELD** in yellow on Notification Tray.
  - Trigger a safety notification ("Low tire pressure") → marked **BYPASSED** in bright red with instant delivery.
  - Demonstrate **Input Gating**: say a voice command while looking away → **Input Gated** badge pops up ("Voice command ignored while eyes off-road!").
- **Rubric Point Addressed**: **Safety Logic & Input Gating (25%)**.

---

## 🕒 Minute 2:30 – 3:00 | System Architecture & Performance

- **Presenter 1 (Narrator)**:
  > *"Our cadenced multi-model architecture (MediaPipe, YOLOv8n, DeepFace, Vosk) maintains a steady 13–15 FPS on CPU. If load spikes, dynamic adaptive frame-skipping ensures system health remains nominal."*
- **Live Action**:
  - Highlight **System Health Badge** (14.2 FPS, Nominal status).
  - Conclude demonstration & take Q&A.
- **Rubric Point Addressed**: **Technical Architecture & Real-Time Performance (25%)**.
