"""Notification Manager for attentiveness gating and safety-bypass queue policy."""

from backend.state import NotificationItem, SharedDriverState
from loguru import logger


class NotificationManager:
    """Manages hold, release, and safety-bypass queues for vehicle notifications."""

    def __init__(self) -> None:
        self.held_notifications: list[NotificationItem] = []

    def evaluate_notifications(
        self,
        incoming_notifications: list[NotificationItem],
        state: SharedDriverState
    ) -> list[NotificationItem]:
        """Process incoming notifications against driver attentiveness state.

        Args:
            incoming_notifications: Raw incoming list.
            state: Current SharedDriverState.

        Returns:
            Processed list of notifications with held / bypassed_hold flags.
        """
        is_distracted_or_drowsy = state.drowsy or state.distracted or state.scores.risk_level in ["HIGH", "CRITICAL"]

        processed: list[NotificationItem] = []

        for notif in incoming_notifications:
            if notif.priority == "safety":
                # Safety notifications always bypass hold queue immediately
                notif.held = False
                notif.bypassed_hold = True
                processed.append(notif)
            else:
                if is_distracted_or_drowsy:
                    notif.held = True
                    notif.bypassed_hold = False
                    if notif.id not in [h.id for h in self.held_notifications]:
                        self.held_notifications.append(notif)
                    processed.append(notif)
                else:
                    notif.held = False
                    notif.bypassed_hold = False
                    processed.append(notif)

        # If driver is no longer distracted, release held notifications
        if not is_distracted_or_drowsy and self.held_notifications:
            logger.info(f"Releasing {len(self.held_notifications)} held notification(s) as driver attention recovered.")
            for h in self.held_notifications:
                h.held = False
                if h.id not in [p.id for p in processed]:
                    processed.append(h)
            self.held_notifications.clear()

        return processed
