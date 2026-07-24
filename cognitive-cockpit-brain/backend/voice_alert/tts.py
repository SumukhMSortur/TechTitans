"""Offline Text-To-Speech (TTS) Voice Alert module using pyttsx3.

Runs non-blocking on background thread with speech queue and cooldown de-duplication.
"""

import queue
import threading
import time
from typing import Optional
from backend.config.settings import settings
from loguru import logger


class VoiceAlertEngine:
    """Non-blocking offline pyttsx3 voice alert engine."""

    def __init__(self) -> None:
        self.speech_queue: queue.Queue = queue.Queue()
        self.last_spoken_message: Optional[str] = None
        self.last_spoken_time: float = 0.0
        self.stopped: bool = False
        self.thread: Optional[threading.Thread] = None

        if settings.ENABLE_TTS:
            self.thread = threading.Thread(target=self._worker_loop, daemon=True)
            self.thread.start()
            logger.info("VoiceAlertEngine worker thread started.")

    def speak(self, text: str, force: bool = False) -> None:
        if not settings.ENABLE_TTS or not text:
            return

        now = time.time()
        if not force:
            if text == self.last_spoken_message and (now - self.last_spoken_time) < settings.TTS_COOLDOWN_SECONDS:
                return

        self.last_spoken_message = text
        self.last_spoken_time = now
        self.speech_queue.put(text)
        logger.info(f"Queued voice alert: '{text}'")

    def _worker_loop(self) -> None:
        engine = None
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty('rate', 160)
            engine.setProperty('volume', 0.9)
        except Exception as e:
            logger.warning(f"Failed to initialize pyttsx3: {e}. Voice alerts disabled.")
            return

        while not self.stopped:
            try:
                text = self.speech_queue.get(timeout=0.5)
                if text and engine:
                    try:
                        engine.say(text)
                        engine.runAndWait()
                    except Exception as speech_err:
                        logger.error(f"TTS playback exception: {speech_err}")
                self.speech_queue.task_done()
            except queue.Empty:
                continue

    def stop(self) -> None:
        self.stopped = True
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        logger.info("VoiceAlertEngine stopped.")


_tts_instance = VoiceAlertEngine()

def speak(text: str, force: bool = False) -> None:
    _tts_instance.speak(text, force=force)
