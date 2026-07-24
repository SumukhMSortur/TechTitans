"""Offline Text-to-Speech (TTS) Voice Alert system using pyttsx3.

Executes asynchronously on a background worker thread with alert de-duplication
and cooldown logic to prevent continuous voice repetition.
"""

import queue
import threading
import time
from typing import Optional
from loguru import logger

from config.settings import settings


class VoiceAlertEngine:
    """Non-blocking offline TTS voice alert manager."""

    def __init__(self) -> None:
        """Initialize TTS queue and background execution thread."""
        self.speech_queue: queue.Queue = queue.Queue()
        self.last_spoken_message: Optional[str] = None
        self.last_spoken_time: float = 0.0
        self.stopped: bool = False
        self.thread: Optional[threading.Thread] = None

        if settings.ENABLE_TTS:
            self.thread = threading.Thread(target=self._worker_loop, daemon=True)
            self.thread.start()
            logger.info("VoiceAlertEngine TTS worker thread initialized.")

    def speak(self, text: str, force: bool = False) -> None:
        """Queue text to be spoken by offline TTS engine.

        Args:
            text: Alert string to speak out loud.
            force: If True, bypasses cooldown checks for critical alerts.
        """
        if not settings.ENABLE_TTS or not text:
            return

        now = time.time()
        # Prevent repetitive speech within cooldown window
        if not force:
            if text == self.last_spoken_message and (now - self.last_spoken_time) < settings.TTS_COOLDOWN_SECONDS:
                return

        self.last_spoken_message = text
        self.last_spoken_time = now
        self.speech_queue.put(text)
        logger.info(f"Queued voice alert: '{text}'")

    def _worker_loop(self) -> None:
        """Background thread initializing pyttsx3 and consuming speech queue."""
        engine = None
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty('rate', 160)   # Clear speaking pace
            engine.setProperty('volume', 0.9) # Audio volume level
        except Exception as e:
            logger.warning(f"Failed to initialize pyttsx3 engine: {e}. Voice alerts disabled.")
            return

        while not self.stopped:
            try:
                text = self.speech_queue.get(timeout=0.5)
                if text and engine:
                    try:
                        engine.say(text)
                        engine.runAndWait()
                    except Exception as speech_err:
                        logger.error(f"Error during TTS playback: {speech_err}")
                self.speech_queue.task_done()
            except queue.Empty:
                continue

    def stop(self) -> None:
        """Stop voice alert worker thread."""
        self.stopped = True
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        logger.info("VoiceAlertEngine stopped.")


_voice_alert_instance = VoiceAlertEngine()

def speak(text: str, force: bool = False) -> None:
    """Module function wrapper for voice alerts."""
    _voice_alert_instance.speak(text, force=force)
