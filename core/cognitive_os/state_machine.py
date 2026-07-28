"""
Cognitive OS lifecycle state machine.
"""

from __future__ import annotations

from enum import Enum


class CognitiveMode(str, Enum):
    IDLE = "idle"
    OBSERVING = "observing"
    RESEARCHING = "researching"
    REASONING = "reasoning"
    DEBATING = "debating"
    DECIDING = "deciding"
    ACTING = "acting"
    VALIDATING = "validating"
    LEARNING = "learning"
    REFLECTING = "reflecting"
    UNCERTAIN = "uncertain"
    ERROR = "error"


class CognitiveStateMachine:
    def __init__(self) -> None:
        self._mode = CognitiveMode.IDLE
        self._previous_mode: CognitiveMode | None = None

    @property
    def mode(self) -> CognitiveMode:
        return self._mode

    @property
    def previous_mode(self) -> CognitiveMode | None:
        return self._previous_mode

    def transition(self, new_mode: CognitiveMode) -> dict[str, str | None]:
        previous = self._mode
        self._previous_mode = previous
        self._mode = new_mode

        return {
            "previous": previous.value,
            "current": new_mode.value,
        }
