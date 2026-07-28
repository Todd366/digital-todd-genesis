"""
In-process event bus for the Cognitive OS.

This is intentionally small and deterministic in v0.5.
It creates a stable extension point for future asynchronous
and distributed event processing.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Callable

from .events import CognitiveEvent


Handler = Callable[[CognitiveEvent], None]


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[str, list[Handler]] = defaultdict(list)
        self._history: list[CognitiveEvent] = []

    def subscribe(self, event_type: str, handler: Handler) -> None:
        if handler not in self._handlers[event_type]:
            self._handlers[event_type].append(handler)

    def publish(self, event: CognitiveEvent) -> None:
        self._history.append(event)

        for handler in self._handlers.get(event.event_type, []):
            handler(event)

        for handler in self._handlers.get("*", []):
            handler(event)

    @property
    def history(self) -> list[CognitiveEvent]:
        return list(self._history)
