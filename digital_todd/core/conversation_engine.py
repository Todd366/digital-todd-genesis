from __future__ import annotations

from typing import Any, Dict, Optional

from digital_todd.memory.memory_manager import (
    MemoryManager,
)


class ConversationEngine:
    """
    Conversation orchestration layer.

    Digital Todd uses this layer to:
        - understand the immediate request
        - retrieve relevant memory
        - preserve conversation history
        - identify missing information
        - route work to specialist capabilities
        - remember the resulting interaction

    This is intentionally separate from the language model.
    """

    def __init__(
        self,
        memory: Optional[MemoryManager] = None,
    ):
        self.memory = (
            memory
            or MemoryManager()
        )

    def classify(
        self,
        message: str,
    ) -> Dict[str, Any]:

        text = message.strip().lower()

        trading_terms = (
            "trade",
            "trading",
            "market",
            "gold",
            "gc=f",
            "signal",
            "setup",
            "long",
            "short",
            "buy",
            "sell",
            "price",
            "analysis",
            "analyse",
            "analyze",
            "bstm",
        )

        memory_terms = (
            "remember",
            "history",
            "previous",
            "last time",
            "before",
            "decision",
            "we discussed",
        )

        learning_terms = (
            "learn",
            "learning",
            "improve",
            "evolve",
            "understand me",
        )

        if any(
            term in text
            for term in trading_terms
        ):
            intent = "trading_intelligence"

        elif any(
            term in text
            for term in memory_terms
        ):
            intent = "memory"

        elif any(
            term in text
            for term in learning_terms
        ):
            intent = "learning"

        else:
            intent = "general"

        return {
            "intent": intent,
            "message": message,
        }

    def context(
        self,
        limit: int = 10,
    ) -> Dict[str, Any]:

        return {
            "recent_conversations": (
                self.memory.recent_conversations(
                    limit
                )
            ),
            "recent_decisions": (
                self.memory.recent_decisions(
                    limit
                )
            ),
            "preferences": (
                self.memory.all_preferences()
            ),
            "recent_learning": (
                self.memory.recent_learning(
                    limit
                )
            ),
        }

    def remember(
        self,
        user_message: str,
        assistant_response: str,
        metadata: Optional[
            Dict[str, Any]
        ] = None,
    ) -> Dict[str, Any]:

        return self.memory.remember_conversation(
            user_message=user_message,
            assistant_response=assistant_response,
            metadata=metadata,
        )
