"""Event Bus — publish/subscribe dispatcher for discrete fatigue events.

Events are synchronous in-process notifications. Handlers are called on the
publisher thread (the orchestrator loop), so they must be fast / non-blocking.

Available event types
---------------------
``yawn_completed``      – a confirmed yawn just finished.
``fatigue_detected``    – the smoothed fatigue score crossed the alert threshold.
``driver_recovered``    – the driver has been back to normal for recovery_duration_s.
``phone_detected``      – phone-in-hand first detected (edge, not sustained).
``looking_away_detected`` – gaze went off-road (edge trigger).
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable

from loguru import logger


class EventBus:
    """Lightweight synchronous pub/sub event dispatcher."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[Callable[[dict[str, Any]], None]]] = defaultdict(list)

    def subscribe(self, event: str, handler: Callable[[dict[str, Any]], None]) -> None:
        """Register *handler* to be called whenever *event* is published."""
        self._handlers[event].append(handler)

    def publish(self, event: str, payload: dict[str, Any] | None = None) -> None:
        """Dispatch *event* to all registered handlers synchronously."""
        payload = payload or {}
        for handler in self._handlers[event]:
            try:
                handler(payload)
            except Exception as exc:
                logger.error(f"EventBus handler error for '{event}': {exc}")


# Module-level singleton shared across the backend.
bus: EventBus = EventBus()
