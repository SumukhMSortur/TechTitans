"""Offline Speech-To-Text (STT) Voice Command listener using Vosk.

Captures microphone speech asynchronously without cloud API keys or internet connection.
Recognizes keywords: 'music', 'call', 'navigate', 'temperature'.
"""

import json
import queue
import threading
from typing import Optional
from loguru import logger

from backend.config.settings import settings


class OfflineVoiceListener:
    """Vosk offline voice command recognizer."""

    def __init__(self) -> None:
        self.latest_command: Optional[str] = None
        self.running: bool = False
        self.thread: Optional[threading.Thread] = None

    def start(self) -> "OfflineVoiceListener":
        """Start background microphone audio listening thread."""
        self.running = True
        self.thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.thread.start()
        logger.info("OfflineVoiceListener thread started.")
        return self

    def _listen_loop(self) -> None:
        """Background loop: listen for voice commands via Vosk STT."""
        try:
            import sounddevice as sd
            from vosk import Model, KaldiRecognizer
        except ImportError:
            logger.warning("Vosk / sounddevice not available. Voice command STT running in mock mode.")
            return

        if not settings.VOSK_MODEL_PATH.exists():
            logger.warning(f"Vosk model path {settings.VOSK_MODEL_PATH} not found. Voice commands disabled.")
            return

        try:
            model = Model(str(settings.VOSK_MODEL_PATH))
            rec = KaldiRecognizer(model, 16000)
            q: queue.Queue = queue.Queue()

            def callback(indata, frames, time_info, status):
                if status:
                    logger.debug(status)
                q.put(bytes(indata))

            with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype='int16', channels=1, callback=callback):
                while self.running:
                    data = q.get()
                    if rec.AcceptWaveform(data):
                        res = json.loads(rec.Result())
                        text = res.get('text', '').lower()
                        if text:
                            logger.info(f"Vosk STT recognized: '{text}'")
                            if "music" in text:
                                self.latest_command = "TOGGLE_MUSIC"
                            elif "call" in text:
                                self.latest_command = "INCOMING_CALL"
                            elif "navigate" in text or "navigation" in text:
                                self.latest_command = "OPEN_NAVIGATION"
                            elif "temp" in text or "temperature" in text:
                                self.latest_command = "ADJUST_TEMP"
        except Exception as e:
            logger.error(f"Vosk STT exception: {e}")

    def consume_command(self) -> Optional[str]:
        """Consume and clear last recognized voice command.

        Returns:
            Command string or None if no command pending.
        """
        cmd = self.latest_command
        self.latest_command = None
        return cmd

    def stop(self) -> None:
        """Stop background STT thread."""
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)
