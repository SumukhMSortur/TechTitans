"""Unit tests for notification manager hold/release queue and SAFETY_BYPASS path."""

from backend.core.notification_manager import NotificationManager
from backend.state import NotificationItem, SharedDriverState, ScoresState


def test_notification_hold_when_distracted():
    """Normal priority notifications must be held when driver is distracted."""
    manager = NotificationManager()
    state = SharedDriverState(distracted=True, scores=ScoresState(risk_level="HIGH"))
    incoming = [NotificationItem(id=1, text="Incoming call", priority="normal")]

    processed = manager.evaluate_notifications(incoming, state)
    assert len(processed) == 1
    assert processed[0].held is True
    assert processed[0].bypassed_hold is False


def test_notification_safety_bypass():
    """Safety priority notifications MUST ALWAYS bypass hold queue immediately."""
    manager = NotificationManager()
    state = SharedDriverState(drowsy=True, distracted=True, scores=ScoresState(risk_level="CRITICAL"))
    incoming = [
        NotificationItem(id=1, text="Incoming call: Friend", priority="normal"),
        NotificationItem(id=2, text="Low tire pressure warning", priority="safety")
    ]

    processed = manager.evaluate_notifications(incoming, state)
    
    # Normal held
    normal_notif = next(n for n in processed if n.id == 1)
    assert normal_notif.held is True

    # Safety bypassed
    safety_notif = next(n for n in processed if n.id == 2)
    assert safety_notif.held is False
    assert safety_notif.bypassed_hold is True
