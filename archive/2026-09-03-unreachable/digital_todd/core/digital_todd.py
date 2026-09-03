from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from digital_todd.core.conversation_engine import (
    ConversationEngine,
)
from digital_todd.memory.memory_manager import (
    MemoryManager,
)
from digital_todd.storage.storage_manager import (
    StorageManager,
)
from digital_todd.trading.bstm_adapter import (
    BSTMAdapter,
)


class DigitalTodd:
    """
    Central Digital Todd product.

    Digital Todd owns:
        - conversation
        - memory
        - personalisation
        - capability routing
        - knowledge integration
        - model integration

    Specialist systems provide domain intelligence.

    Current specialist:
        BSTM-X -> trading intelligence

    Current trading mode:
        SIGNAL_ONLY
    """

    PRODUCT_NAME = "Digital Todd"
    VERSION = "0.2.0"

    def __init__(
        self,
        ticker: str = "GC=F",
        storage_root: str = (
            "digital_todd/storage/data"
        ),
    ):

        self.ticker = ticker

        # ---------------------------------------------------------
        # PERSISTENT INFRASTRUCTURE
        # ---------------------------------------------------------

        self.storage = StorageManager(
            root=storage_root,
        )

        self.memory = MemoryManager(
            storage=self.storage,
        )

        self.conversation = ConversationEngine(
            memory=self.memory,
        )

        # ---------------------------------------------------------
        # SPECIALISTS
        # ---------------------------------------------------------

        self.bstm = BSTMAdapter(
            ticker=ticker,
        )

        self.specialists = {
            "trading_intelligence": self.bstm,
        }

        # ---------------------------------------------------------
        # SESSION
        # ---------------------------------------------------------

        self.session_started = (
            datetime.now(
                timezone.utc
            ).isoformat()
        )

        self.conversation_count = 0

    # -------------------------------------------------------------
    # IDENTITY
    # -------------------------------------------------------------

    def identity(
        self,
    ) -> Dict[str, Any]:

        return {
            "product": self.PRODUCT_NAME,
            "version": self.VERSION,
            "session_started": (
                self.session_started
            ),
            "ticker": self.ticker,
            "specialists": list(
                self.specialists.keys()
            ),
            "memory": self.memory.summary(),
            "execution": {
                "enabled": False,
                "mode": "SIGNAL_ONLY",
            },
        }

    # -------------------------------------------------------------
    # CAPABILITIES
    # -------------------------------------------------------------

    def capabilities(
        self,
    ) -> Dict[str, Any]:

        return {
            name: specialist.capability_info()
            for name, specialist
            in self.specialists.items()
        }

    # -------------------------------------------------------------
    # MARKET ANALYSIS
    # -------------------------------------------------------------

    def analyse_market(
        self,
    ) -> Dict[str, Any]:

        self.conversation_count += 1

        result = self.bstm.analyse()

        return {
            "product": self.PRODUCT_NAME,
            "request": "market_analysis",
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "result": result,
        }

    # -------------------------------------------------------------
    # MARKET EXPLANATION
    # -------------------------------------------------------------

    def explain_market(
        self,
        analysis: Optional[
            Dict[str, Any]
        ] = None,
    ) -> str:

        if analysis is None:
            analysis = self.analyse_market()

        result = analysis["result"]

        intelligence = result[
            "intelligence"
        ]

        global_data = intelligence[
            "global"
        ]

        m1 = intelligence[
            "m1_confirmation"
        ]

        decision = result[
            "decision"
        ]

        view = result[
            "digital_todd_view"
        ]

        price = result[
            "market"
        ].get(
            "current_price"
        )

        confidence = global_data.get(
            "confidence"
        )

        agreement = global_data.get(
            "agreement_score"
        )

        evidence = global_data.get(
            "evidence_density"
        )

        action = decision.get(
            "action"
        )

        lines = [
            f"Digital Todd market update "
            f"for {self.ticker}.",
            "",
            f"Current reference price: "
            f"{price}.",
            "",
            "Here's what I'm seeing:",
            "",
            f"Global bias: "
            f"{global_data.get('combined_bias')}.",
            f"Confidence: {confidence}%.",
            f"Timeframe agreement: "
            f"{agreement}.",
            f"Evidence density: "
            f"{evidence}.",
            "",
            f"Bullish timeframes: "
            f"{view['timeframe_alignment']['bullish']}.",
            f"Bearish timeframes: "
            f"{view['timeframe_alignment']['bearish']}.",
            f"Neutral or mixed: "
            f"{view['timeframe_alignment']['neutral_or_mixed']}.",
            "",
            f"M1 confirmation: "
            f"{m1.get('confirmed')}.",
            f"M1 event: "
            f"{m1.get('event')}.",
            "",
            f"My current decision is "
            f"{action}.",
            "",
            f"Reason: "
            f"{decision.get('reason')}.",
            "",
            view.get(
                "conclusion",
                "",
            ),
            "",
            "I'm currently operating in "
            "SIGNAL_ONLY mode. "
            "No live order will be placed.",
        ]

        return "\n".join(lines)

    # -------------------------------------------------------------
    # REQUEST ROUTER
    # -------------------------------------------------------------

    def ask(
        self,
        message: str,
    ) -> Dict[str, Any]:

        self.conversation_count += 1

        classification = (
            self.conversation.classify(
                message
            )
        )

        context = (
            self.conversation.context()
        )

        intent = classification[
            "intent"
        ]

        # ---------------------------------------------------------
        # TRADING
        # ---------------------------------------------------------

        if intent == (
            "trading_intelligence"
        ):

            analysis = (
                self.analyse_market()
            )

            response = (
                self.explain_market(
                    analysis
                )
            )

            result = analysis[
                "result"
            ]

            decision = result[
                "decision"
            ]

            self.memory.remember_decision(
                decision=decision,
                context={
                    "user_message": message,
                    "ticker": self.ticker,
                    "global": result[
                        "intelligence"
                    ].get(
                        "global",
                        {},
                    ),
                },
            )

            self.conversation.remember(
                user_message=message,
                assistant_response=response,
                metadata={
                    "intent": intent,
                    "specialist": "BSTM-X",
                },
            )

            return {
                "product": self.PRODUCT_NAME,
                "intent": intent,
                "message": message,
                "response": response,
                "analysis": analysis,
                "memory_used": True,
                "context": context,
            }

        # ---------------------------------------------------------
        # MEMORY
        # ---------------------------------------------------------

        if intent == "memory":

            summary = (
                self.memory.summary()
            )

            response = (
                "I have persistent memory enabled. "
                f"I currently have recorded "
                f"{summary['conversation_count']} "
                "conversation memories, "
                f"{summary['decision_count']} "
                "decision memories, and "
                f"{summary['learning_count']} "
                "learning observations."
            )

            self.conversation.remember(
                user_message=message,
                assistant_response=response,
                metadata={
                    "intent": intent,
                },
            )

            return {
                "product": self.PRODUCT_NAME,
                "intent": intent,
                "message": message,
                "response": response,
                "memory_used": True,
                "context": context,
            }

        # ---------------------------------------------------------
        # LEARNING
        # ---------------------------------------------------------

        if intent == "learning":

            response = (
                "I'm building a persistent learning layer "
                "so I can improve my understanding of your "
                "decisions, preferences, communication style, "
                "and project history over time. "
                "I currently record learning observations "
                "separately from conversation history."
            )

            self.memory.remember_learning(
                observation=message,
                category="user_learning_request",
                evidence={
                    "source": "conversation",
                },
            )

            self.conversation.remember(
                user_message=message,
                assistant_response=response,
                metadata={
                    "intent": intent,
                },
            )

            return {
                "product": self.PRODUCT_NAME,
                "intent": intent,
                "message": message,
                "response": response,
                "memory_used": True,
                "context": context,
            }

        # ---------------------------------------------------------
        # GENERAL
        # ---------------------------------------------------------

        response = (
            "I'm here, Todd. I understand the request, "
            "but I don't yet have a specialist capability "
            "connected for that task. "
            "I can currently use BSTM-X for trading "
            "intelligence, while my memory layer is being "
            "built to retain our history and decisions."
        )

        self.conversation.remember(
            user_message=message,
            assistant_response=response,
            metadata={
                "intent": intent,
            },
        )

        return {
            "product": self.PRODUCT_NAME,
            "intent": intent,
            "message": message,
            "response": response,
            "memory_used": True,
            "context": context,
        }
