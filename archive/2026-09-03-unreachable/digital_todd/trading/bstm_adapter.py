from __future__ import annotations

from typing import Any, Dict, Optional

from engines.bstm_x.core.digital_todd_trading import (
    DigitalToddTradingEngine,
)


class BSTMAdapter:
    """
    Adapter between the Digital Todd product and BSTM-X.

    Digital Todd owns the conversation.
    BSTM-X owns specialist trading intelligence.

    This adapter keeps the two systems loosely coupled.
    """

    name = "BSTM-X"
    capability = "trading_intelligence"

    def __init__(
        self,
        ticker: str = "GC=F",
    ):
        self.engine = DigitalToddTradingEngine(
            ticker=ticker,
            tick_size=0.10,
            minimum_risk_reward=2.0,
        )

    def analyse(
        self,
    ) -> Dict[str, Any]:
        """
        Run BSTM-X and return the complete product-level
        trading intelligence result.
        """

        return self.engine.analyse()

    def report(
        self,
        result: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Return a human-readable BSTM-X report.
        """

        return self.engine.report(result)

    def capability_info(
        self,
    ) -> Dict[str, Any]:
        """
        Describe what this specialist can do.
        """

        return {
            "name": self.name,
            "capability": self.capability,
            "mode": self.engine.MODE,
            "execution_enabled": False,
            "features": [
                "multi-timeframe market analysis",
                "BSTM-X trading intelligence",
                "eight-module analysis stack",
                "global market bias",
                "confidence analysis",
                "timeframe alignment",
                "M1 confirmation",
                "LONG / SHORT / WAIT decision",
                "trade-plan generation",
                "risk/reward analysis",
                "signal generation",
            ],
        }
