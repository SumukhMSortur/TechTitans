"""Threaded webcam frame reader for high performance, non-blocking capture.

Sustains maximum frame rate by running frame retrieval on a dedicated worker thread.
"""

import threading
import time
from typing import Optional
import cv2
import numpy as np
from loguru import logger

from config.settings import settings


class CameraStream:
    """Threaded camera stream reader using OpenCV."""

    def __init__(self, camera_index: int = settings.CAMERA_INDEX) -> None:
        """Initialize webcam device and thread state.

        Args:
            camera_index: Device index for video capture.
        """
        self.camera_index: int = camera_index
        self.cap: Optional[cv2.VideoCapture] = None
        self.frame: Optional[np.ndarray] = None
        self.ret: bool = False
        self.stopped: bool = False
        self.lock: threading.Lock = threading.Lock()
        self.thread: Optional[threading.Thread] = None

    def start(self) -> "CameraStream":
        """Start the video capture thread.

        Returns:
            Self reference for chaining.
        """
        self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW) if cv2.os.name == 'nt' else cv2.VideoCapture(self.camera_index)
        if not self.cap or not self.cap.isOpened():
            logger.warning(f"Failed to open primary camera index {self.camera_index}, retrying standard capture...")
            self.cap = cv2.VideoCapture(self.camera_index)
            
        if not self.cap.isOpened():
            logger.error(f"Cannot initialize camera device index {self.camera_index}")
            self.ret = False
            return self

        # Set resolution for fast processing
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.ret, self.frame = self.cap.read()

        self.stopped = False
        self.thread = threading.Thread(target=self._update, daemon=True)
        self.thread.start()
        logger.info(f"Threaded camera stream started on device {self.camera_index}")
        return self

    def _update(self) -> None:
        """Worker loop updating the latest frame asynchronously."""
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
        """Read the latest captured frame safely.

        Returns:
            Tuple of (status_boolean, frame_ndarray_or_None).
        """
        with self.lock:
            if self.frame is None:
                return False, None
            return self.ret, self.frame.copy()

    def stop(self) -> None:
        """Stop thread execution and release video capture resource."""
        self.stopped = True
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        if self.cap and self.cap.isOpened():
            self.cap.release()
        logger.info("Camera stream thread released.")
