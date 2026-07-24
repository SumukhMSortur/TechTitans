"""Occupant-Left-Behind Safety Monitor.

Triggers occupant_left_behind alarm flag if vehicle ignition is turned OFF
and face landmark tracking continues to detect an occupant after timeout.
"""

import time
from loguru import logger


class OccupantMonitor:
    """Monitors child/occupant left behind scenarios."""

    def __init__(self) -> None:
        self.ignition_on: bool = True
        self.ignition_off_time: float = 0.0

    def set_ignition(self, status_on: bool) -> None:
        """Set ignition status (True = ON, False = OFF)."""
        if self.ignition_on and not status_on:
            self.ignition_off_time = time.time()
            logger.info("Vehicle ignition turned OFF. Monitoring occupant left behind state...")
        self.ignition_on = status_on

    def check(self, face_detected: bool) -> bool:
        """Check if occupant is left behind.

        Returns:
            Boolean alarm flag.
        """
        if self.ignition_on:
            return False

        if not face_detected:
            return False

        elapsed = time.time() - self.ignition_off_time
        if elapsed > 10.0: # 10 seconds post-ignition-off timeout
            logger.warning("OCCUPANT LEFT BEHIND ALERT: Face detected 10s after ignition OFF!")
            return True

        return False
