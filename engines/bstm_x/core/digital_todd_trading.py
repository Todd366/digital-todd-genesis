from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from engines.bstm_x.core.bstm_engine import BSTMEngine
from engines.bstm_x.core.decision_engine import DecisionEngine
from engines.bstm_x.core.trade_plan import TradePlanEngine


class DigitalToddTradingEngine:
    """
    Product-level trading intelligence engine for Digital Todd.

    Current mode:
        SIGNAL_ONLY

    Digital Todd can:
        - Load market data
        - Analyse multiple timeframes
        - Run the BSTM-X intelligence stack
        - Produce a global market view
        - Make a LONG / SHORT / WAIT decision
        - Build a structured trade plan
        - Explain the reasoning
        - Prepare a signal for future execution

    Digital Todd does NOT execute live trades here.
    """

    MODE = "SIGNAL_ONLY"

    def __init__(
        self,
        ticker: str = "GC=F",
        tick_size: float = 0.10,
        minimum_risk_reward: float = 2.0,
        min_global_confidence: float = 60.0,
        min_agreement_score: float = 0.50,
        min_evidence_density: float = 0.40,
    ):
        self.ticker = ticker

        self.bstm = BSTMEngine()

        self.decision_engine = DecisionEngine(
            min_global_confidence=min_global_confidence,
            min_agreement_score=min_agreement_score,
            min_evidence_density=min_evidence_density,
        )

        self.trade_plan_engine = TradePlanEngine(
            tick_size=tick_size,
            minimum_risk_reward=minimum_risk_reward,
        )

    def analyse(self) -> Dict[str, Any]:
        """
        Run the complete Digital Todd trading intelligence pipeline.

        Returns a product-level market intelligence object.
        """

        timestamp = datetime.now(timezone.utc).isoformat()

        # ---------------------------------------------------------
        # 1. BSTM-X MARKET ANALYSIS
        # ---------------------------------------------------------

        analysis = self.bstm.analyze()

        # ---------------------------------------------------------
        # 2. DECISION
        # ---------------------------------------------------------

        decision = self.decision_engine.decide(analysis)

        # ---------------------------------------------------------
        # 3. CURRENT MARKET PRICE
        # ---------------------------------------------------------

        current_price = self._get_current_price(analysis)

        # ---------------------------------------------------------
        # 4. TRADE PLAN
        # ---------------------------------------------------------

        trade_plan = self.trade_plan_engine.build(
            decision=decision,
            current_price=current_price,
        )

        # ---------------------------------------------------------
        # 5. DIGITAL TODD PRODUCT OUTPUT
        # ---------------------------------------------------------

        result = {
            "product": "Digital Todd",
            "engine": "BSTM-X",
            "mode": self.MODE,

            "ticker": self.ticker,
            "timestamp": timestamp,

            "market": {
                "current_price": current_price,
                "timeframes": self._timeframe_summary(analysis),
            },

            "intelligence": {
                "narratives": analysis.get(
                    "narratives",
                    {},
                ),
                "global": analysis.get(
                    "global",
                    {},
                ),
                "m1_confirmation": analysis.get(
                    "m1_confirmation",
                    {},
                ),
                "round_one": analysis.get(
                    "round_one",
                    {},
                ),
            },

            "decision": decision.to_dict(),

            "trade_plan": trade_plan.to_dict(),

            "signal": {
                "action": decision.action,
                "side": decision.side,
                "confidence": decision.confidence,
                "approved": trade_plan.approved,
                "execution_ready": False,
                "execution_mode": self.MODE,
            },

            "digital_todd_view": self._build_view(
                analysis,
                decision,
                trade_plan,
            ),

            "execution": {
                "enabled": False,
                "mode": self.MODE,
                "broker_connected": False,
                "order_placed": False,
            },
        }

        return result

    # -------------------------------------------------------------
    # CURRENT PRICE
    # -------------------------------------------------------------

    def _get_current_price(
        self,
        analysis: Dict[str, Any],
    ) -> Optional[float]:

        timeframes = analysis.get(
            "timeframes",
            {},
        )

        # Prefer M1 as the execution reference.
        for tf in ("M1", "M15", "H1", "H4", "D1"):
            df = timeframes.get(tf)

            if df is None or df.empty:
                continue

            try:
                return float(
                    df["close"].iloc[-1]
                )
            except (
                KeyError,
                IndexError,
                TypeError,
                ValueError,
            ):
                continue

        return None

    # -------------------------------------------------------------
    # TIMEFRAME SUMMARY
    # -------------------------------------------------------------

    def _timeframe_summary(
        self,
        analysis: Dict[str, Any],
    ) -> Dict[str, Any]:

        timeframes = analysis.get(
            "timeframes",
            {},
        )

        stale = analysis.get(
            "stale",
            {},
        )

        summary = {}

        for tf, df in timeframes.items():

            if df is None or df.empty:
                summary[tf] = {
                    "rows": 0,
                    "stale": stale.get(
                        tf,
                        True,
                    ),
                    "last_price": None,
                }
                continue

            try:
                last_price = float(
                    df["close"].iloc[-1]
                )
            except (
                KeyError,
                IndexError,
                TypeError,
                ValueError,
            ):
                last_price = None

            summary[tf] = {
                "rows": len(df),
                "stale": stale.get(
                    tf,
                    True,
                ),
                "last_price": last_price,
                "first_timestamp": str(
                    df.index[0]
                ),
                "last_timestamp": str(
                    df.index[-1]
                ),
            }

        return summary

    # -------------------------------------------------------------
    # DIGITAL TODD MARKET VIEW
    # -------------------------------------------------------------

    def _build_view(
        self,
        analysis: Dict[str, Any],
        decision: Any,
        trade_plan: Any,
    ) -> Dict[str, Any]:

        global_data = analysis.get(
            "global",
            {},
        )

        narratives = analysis.get(
            "narratives",
            {},
        )

        m1 = analysis.get(
            "m1_confirmation",
            {},
        )

        bullish = [
            tf
            for tf, narrative in narratives.items()
            if narrative.get(
                "label"
            ) == "bullish"
        ]

        bearish = [
            tf
            for tf, narrative in narratives.items()
            if narrative.get(
                "label"
            ) == "bearish"
        ]

        neutral = [
            tf
            for tf, narrative in narratives.items()
            if narrative.get(
                "label"
            ) not in {
                "bullish",
                "bearish",
            }
        ]

        if decision.action == "LONG":
            conclusion = (
                "Digital Todd identifies a bullish trading opportunity "
                "with sufficient directional evidence and confirmation."
            )

        elif decision.action == "SHORT":
            conclusion = (
                "Digital Todd identifies a bearish trading opportunity "
                "with sufficient directional evidence and confirmation."
            )

        else:
            conclusion = (
                "Digital Todd does not currently identify a sufficiently "
                "validated trading opportunity. The correct action is WAIT."
            )

        return {
            "conclusion": conclusion,

            "global_bias": global_data.get(
                "combined_bias"
            ),

            "global_confidence": global_data.get(
                "confidence"
            ),

            "agreement_score": global_data.get(
                "agreement_score"
            ),

            "evidence_density": global_data.get(
                "evidence_density"
            ),

            "timeframe_alignment": {
                "bullish": bullish,
                "bearish": bearish,
                "neutral_or_mixed": neutral,
            },

            "m1_confirmation": {
                "confirmed": m1.get(
                    "confirmed",
                    False,
                ),
                "event": m1.get(
                    "event",
                    "",
                ),
            },

            "decision_reason": decision.reason,

            "trade_plan_approved": trade_plan.approved,

            "invalidation": trade_plan.invalidation,
        }

    # -------------------------------------------------------------
    # HUMAN-READABLE REPORT
    # -------------------------------------------------------------

    def report(
        self,
        result: Optional[Dict[str, Any]] = None,
    ) -> str:

        if result is None:
            result = self.analyse()

        decision = result["decision"]
        intelligence = result["intelligence"]
        view = result["digital_todd_view"]

        global_data = intelligence["global"]
        m1 = intelligence["m1_confirmation"]

        lines = [
            "=" * 70,
            "DIGITAL TODD — TRADING INTELLIGENCE",
            "=" * 70,
            "",
            f"PRODUCT: {result['product']}",
            f"ENGINE: {result['engine']}",
            f"MODE: {result['mode']}",
            f"MARKET: {result['ticker']}",
            f"PRICE: {result['market']['current_price']}",
            "",
            "GLOBAL MARKET VIEW",
            f"BIAS: {global_data.get('combined_bias')}",
            f"CONFIDENCE: {global_data.get('confidence')}%",
            f"AGREEMENT: {global_data.get('agreement_score')}",
            f"EVIDENCE DENSITY: {global_data.get('evidence_density')}",
            "",
            "TIMEFRAME ALIGNMENT",
            f"BULLISH: {view['timeframe_alignment']['bullish']}",
            f"BEARISH: {view['timeframe_alignment']['bearish']}",
            f"NEUTRAL/MIXED: "
            f"{view['timeframe_alignment']['neutral_or_mixed']}",
            "",
            "M1 CONFIRMATION",
            f"CONFIRMED: {m1.get('confirmed')}",
            f"EVENT: {m1.get('event')}",
            "",
            "DIGITAL TODD DECISION",
            f"ACTION: {decision['action']}",
            f"SIDE: {decision['side']}",
            f"CONFIDENCE: {decision['confidence']}%",
            f"REASON: {decision['reason']}",
            "",
            "TRADE PLAN",
            f"APPROVED: {result['trade_plan']['approved']}",
            f"ENTRY: {result['trade_plan']['entry']}",
            f"STOP: {result['trade_plan']['stop_loss']}",
            f"TP1: {result['trade_plan']['take_profit_1']}",
            f"TP2: {result['trade_plan']['take_profit_2']}",
            f"TP3: {result['trade_plan']['take_profit_3']}",
            f"R:R TP1: {result['trade_plan']['risk_reward_tp1']}",
            "",
            "DIGITAL TODD VIEW",
            view["conclusion"],
            "",
            f"INVALIDATION: {view['invalidation']}",
            "",
            "EXECUTION",
            "SIGNAL ONLY — LIVE EXECUTION DISABLED",
            "",
            "=" * 70,
        ]

        return "\n".join(lines)
