"""Automotive Notification Manager with attentiveness hold/release queue logic.

Buffers non-critical incoming notifications (calls, messages, vehicle maintenance) when driver
attentiveness is compromised, releasing them when attention recovers.
Safety alerts explicitly execute a SAFETY_BYPASS to deliver instantly.
"""

from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger


@dataclass
class AutomotiveNotification:
    """Structure representing an incoming cockpit alert or notification."""
    id: str
    category: str              # 'NAVIGATION' | 'MESSAGE' | 'CALL' | 'SAFETY_WARNING'
    title: str
    message: str
    priority: str              # 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'
    created_at: datetime = field(default_factory=datetime.now)


class NotificationManager:
    """Manages hold and release queues for vehicle notifications based on driver state."""

    def __init__(self) -> None:
        """Initialize empty held notification buffer and delivered log."""
        self.held_queue: list[AutomotiveNotification] = []
        self.delivered_history: list[dict] = []

    def receive_notification(
        self,
        notification: AutomotiveNotification,
        notification_action: str
    ) -> str:
        """Process incoming notification against current notification_action policy.

        Args:
            notification: Incoming notification object.
            notification_action: Action policy ('RELEASE' | 'HOLD' | 'SAFETY_BYPASS').

        Returns:
            Status string: 'DELIVERED', 'HELD', or 'BYPASSED'.
        """
        # Critical safety alerts always bypass hold queue immediately
        if notification.priority == "CRITICAL" or notification_action == "SAFETY_BYPASS":
            self._deliver(notification, reason="SAFETY_BYPASS_TRIGGERED")
            return "BYPASSED"

        if notification_action == "HOLD":
            self.held_queue.append(notification)
            logger.info(f"Notification HELD due to driver distraction/fatigue: [{notification.category}] {notification.title}")
            return "HELD"

        # RELEASE state: deliver new notification and flush held queue
        self._deliver(notification, reason="DRIVER_ATTENTIVE")
        self.flush_held_queue()
        return "DELIVERED"

    def flush_held_queue(self) -> int:
        """Release all buffered notifications once driver attention recovers.

        Returns:
            Number of notifications flushed and delivered.
        """
        count = len(self.held_queue)
        if count == 0:
            return 0

        logger.info(f"Flushing {count} held notification(s) as driver attentiveness recovered.")
        for notif in self.held_queue:
            self._deliver(notif, reason="QUEUE_FLUSHED_ATTENTION_RECOVERED")
        
        self.held_queue.clear()
        return count

    def _deliver(self, notification: AutomotiveNotification, reason: str) -> None:
        """Log and record delivered notification."""
        self.delivered_history.append({
            "id": notification.id,
            "category": notification.category,
            "title": notification.title,
            "message": notification.message,
            "delivered_at": datetime.now().isoformat(),
            "delivery_reason": reason
        })
        logger.info(f"Notification DELIVERED ({reason}): [{notification.category}] {notification.title}")

    def get_held_count(self) -> int:
        """Get total count of currently held notifications."""
        return len(self.held_queue)
