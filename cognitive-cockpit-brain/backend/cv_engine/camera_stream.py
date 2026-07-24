"""Threaded webcam frame reader for fast non-blocking frame retrieval."""

import threading
import time
from typing import Optional
import cv2
import numpy as np
from loguru import logger

from backend.config.settings import settings


class CameraStream:
    """Threaded OpenCV video capture reader."""

    def __init__(self, camera_index: int = settings.CAMERA_INDEX) -> None:
        self.camera_index: int = camera_index
        self.cap: Optional[cv2.VideoCapture] = None
        self.frame: Optional[np.ndarray] = None
        self.ret: bool = False
        self.stopped: bool = False
        self.lock: threading.Lock = threading.Lock()
        self.thread: Optional[threading.Thread] = None

    def start(self) -> "CameraStream":
        self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW) if cv2.os.name == 'nt' else cv2.VideoCapture(self.camera_index)
        if not self.cap or not self.cap.isOpened():
            self.cap = cv2.VideoCapture(self.camera_index)

        if not self.cap.isOpened():
            logger.error(f"Cannot open camera index {self.camera_index}")
            self.ret = False
            return self

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.ret, self.frame = self.cap.read()

        self.stopped = False
        self.thread = threading.Thread(target=self._update, daemon=True)
        self.thread.start()
        logger.info(f"Camera stream thread started on device {self.camera_index}")
        return self

    def _update(self) -> None:
        while not self.stopped:
            if not self.cap or not self.cap.isOpened():
                time.sleep(0.01)
                continue
            ret, frame = self.cap.read()
            with self.lock:
                self.ret = ret
                if ret and frame is not None:
                    self.frame = frame
            time.sleep(0.005)

    def read(self) -> tuple[bool, Optional[np.ndarray]]:
        with self.lock:
            if self.frame is None:
                return False, None
            return self.ret, self.frame.copy()

    def stop(self) -> None:
        self.stopped = True
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        if self.cap and self.cap.isOpened():
            self.cap.release()
        logger.info("Camera stream stopped.")
