"""Distraction tracking module.

Evaluates gaze direction, head pose orientation, and phone presence to determine distraction state.
"""


class DistractionTracker:
    """Evaluates driver distraction status."""

    @staticmethod
    def is_distracted(
        gaze_direction: str,
        head_pose: dict[str, float],
        phone_near_hand: bool
    ) -> bool:
        """Determine whether driver is currently distracted.

        Args:
            gaze_direction: Direction of gaze ('road', 'left', 'right', 'down', 'up').
            head_pose: Dict containing yaw, pitch, roll angles.
            phone_near_hand: Whether mobile device is held in hand region.

        Returns:
            Boolean distraction status.
        """
        if gaze_direction != "road":
            return True
        if phone_near_hand:
            return True
        yaw = abs(head_pose.get("yaw", 0.0))
        pitch = abs(head_pose.get("pitch", 0.0))
        if yaw > 25.0 or pitch > 20.0:
            return True
        return False
