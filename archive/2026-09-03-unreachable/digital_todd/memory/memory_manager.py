from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from digital_todd.storage.storage_manager import (
    StorageManager,
)


class MemoryManager:
    """
    Persistent memory layer for Digital Todd.

    Memory is deliberately separated by type so that:
        - conversation history
        - decisions
        - preferences
        - communication style
        - learning observations

    do not become one unstructured data dump.
    """

    def __init__(
        self,
        storage: Optional[StorageManager] = None,
    ):
        self.storage = (
            storage
            or StorageManager()
        )

    def _timestamp(self) -> str:
        return datetime.now(
            timezone.utc
        ).isoformat()

    # ---------------------------------------------------------
    # CONVERSATION MEMORY
    # ---------------------------------------------------------

    def remember_conversation(
        self,
        user_message: str,
        assistant_response: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:

        record = {
            "timestamp": self._timestamp(),
            "user": user_message,
            "assistant": assistant_response,
            "metadata": metadata or {},
        }

        self.storage.append(
            "conversation_memory",
            record,
        )

        return record

    def recent_conversations(
        self,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:

        records = self.storage.load(
            "conversation_memory",
            default=[],
        )

        if not isinstance(records, list):
            return []

        return records[-limit:]

    # ---------------------------------------------------------
    # DECISION MEMORY
    # ---------------------------------------------------------

    def remember_decision(
        self,
        decision: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:

        record = {
            "timestamp": self._timestamp(),
            "decision": decision,
            "context": context or {},
        }

        self.storage.append(
            "decision_memory",
            record,
        )

        return record

    def recent_decisions(
        self,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:

        records = self.storage.load(
            "decision_memory",
            default=[],
        )

        if not isinstance(records, list):
            return []

        return records[-limit:]

    # ---------------------------------------------------------
    # PREFERENCES
    # ---------------------------------------------------------

    def set_preference(
        self,
        key: str,
        value: Any,
        source: str = "conversation",
    ) -> Dict[str, Any]:

        preferences = self.storage.load(
            "preferences",
            default={},
        )

        if not isinstance(preferences, dict):
            preferences = {}

        preferences[key] = {
            "value": value,
            "source": source,
            "updated_at": self._timestamp(),
        }

        self.storage.save(
            "preferences",
            preferences,
        )

        return preferences[key]

    def get_preference(
        self,
        key: str,
        default: Any = None,
    ) -> Any:

        preferences = self.storage.load(
            "preferences",
            default={},
        )

        if not isinstance(preferences, dict):
            return default

        record = preferences.get(key)

        if not isinstance(record, dict):
            return default

        return record.get(
            "value",
            default,
        )

    def all_preferences(self) -> Dict[str, Any]:

        return self.storage.load(
            "preferences",
            default={},
        )

    # ---------------------------------------------------------
    # STYLE MEMORY
    # ---------------------------------------------------------

    def update_style_observation(
        self,
        observation: Dict[str, Any],
    ) -> Dict[str, Any]:

        record = {
            "timestamp": self._timestamp(),
            **observation,
        }

        self.storage.append(
            "style_memory",
            record,
        )

        return record

    def style_observations(
        self,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:

        records = self.storage.load(
            "style_memory",
            default=[],
        )

        if not isinstance(records, list):
            return []

        return records[-limit:]

    # ---------------------------------------------------------
    # LEARNING MEMORY
    # ---------------------------------------------------------

    def remember_learning(
        self,
        observation: str,
        category: str = "general",
        evidence: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:

        record = {
            "timestamp": self._timestamp(),
            "category": category,
            "observation": observation,
            "evidence": evidence or {},
        }

        self.storage.append(
            "learning_memory",
            record,
        )

        return record

    def recent_learning(
        self,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:

        records = self.storage.load(
            "learning_memory",
            default=[],
        )

        if not isinstance(records, list):
            return []

        return records[-limit:]

    # ---------------------------------------------------------
    # MEMORY SUMMARY
    # ---------------------------------------------------------

    def summary(self) -> Dict[str, Any]:

        conversations = self.storage.load(
            "conversation_memory",
            default=[],
        )

        decisions = self.storage.load(
            "decision_memory",
            default=[],
        )

        style = self.storage.load(
            "style_memory",
            default=[],
        )

        learning = self.storage.load(
            "learning_memory",
            default=[],
        )

        preferences = self.storage.load(
            "preferences",
            default={},
        )

        return {
            "conversation_count": len(
                conversations
            ) if isinstance(
                conversations,
                list,
            ) else 0,

            "decision_count": len(
                decisions
            ) if isinstance(
                decisions,
                list,
            ) else 0,

            "style_observation_count": len(
                style
            ) if isinstance(
                style,
                list,
            ) else 0,

            "learning_count": len(
                learning
            ) if isinstance(
                learning,
                list,
            ) else 0,

            "preference_count": len(
                preferences
            ) if isinstance(
                preferences,
                dict,
            ) else 0,
        }
