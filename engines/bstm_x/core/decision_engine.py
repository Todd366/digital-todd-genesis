from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, Optional


@dataclass
class TradingDecision:
    action: str
    side: Optional[str]
    confidence: float
    reason: str
    global_bias: float
    global_confidence: float
    agreement_score: float
    evidence_density: float
    m1_confirmed: bool
    m1_event: str
    timeframe_alignment: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class DecisionEngine:
    """
    Converts BSTM-X analysis into a trading decision.

    Possible actions:
        LONG
        SHORT
        WAIT

    This layer does NOT execute trades.
    It only interprets the analysis and decides whether
    the conditions are sufficient for a trade.
    """

    def __init__(
        self,
        min_global_confidence: float = 60.0,
        min_agreement_score: float = 0.50,
        min_evidence_density: float = 0.40,
    ):
        self.min_global_confidence = min_global_confidence
        self.min_agreement_score = min_agreement_score
        self.min_evidence_density = min_evidence_density

    def decide(self, analysis: Dict[str, Any]) -> TradingDecision:
        global_data = analysis.get("global", {})
        narratives = analysis.get("narratives", {})
        m1 = analysis.get("m1_confirmation", {})

        side_value = global_data.get("side", 0)
        global_bias = float(global_data.get("combined_bias", 0.0))
        global_confidence = float(global_data.get("confidence", 0.0))
        agreement_score = float(global_data.get("agreement_score", 0.0))
        evidence_density = float(
            global_data.get("evidence_density", 0.0)
        )

        m1_confirmed = bool(m1.get("confirmed", False))
        m1_event = str(m1.get("event", ""))

        bullish_timeframes = [
            tf for tf, n in narratives.items()
            if n.get("label") == "bullish"
        ]

        bearish_timeframes = [
            tf for tf, n in narratives.items()
            if n.get("label") == "bearish"
        ]

        alignment = {
            "bullish": bullish_timeframes,
            "bearish": bearish_timeframes,
            "neutral_or_mixed": [
                tf for tf, n in narratives.items()
                if n.get("label") not in {"bullish", "bearish"}
            ],
        }

        # ---------------------------------------------------------
        # HARD SAFETY GATE
        # ---------------------------------------------------------
        # Never trade without sufficient confidence, agreement,
        # evidence, and lower-timeframe confirmation.
        # ---------------------------------------------------------

        if global_confidence < self.min_global_confidence:
            return self._wait(
                analysis,
                "Global confidence below execution threshold.",
                alignment,
            )

        if agreement_score < self.min_agreement_score:
            return self._wait(
                analysis,
                "Timeframe agreement is too weak for execution.",
                alignment,
            )

        if evidence_density < self.min_evidence_density:
            return self._wait(
                analysis,
                "Evidence density is too low for execution.",
                alignment,
            )

        # ---------------------------------------------------------
        # DIRECTIONAL DECISION
        # ---------------------------------------------------------

        if side_value > 0:
            if not m1_confirmed:
                return self._wait(
                    analysis,
                    "Bullish directional bias exists, but M1 confirmation "
                    "has not been established.",
                    alignment,
                )

            if "bearish" in m1_event.lower():
                return self._wait(
                    analysis,
                    "Higher-timeframe bias is bullish, but M1 structure "
                    "is currently bearish.",
                    alignment,
                )

            return TradingDecision(
                action="LONG",
                side="LONG",
                confidence=global_confidence,
                reason=(
                    "Bullish evidence is sufficiently aligned and "
                    "lower-timeframe confirmation is present."
                ),
                global_bias=global_bias,
                global_confidence=global_confidence,
                agreement_score=agreement_score,
                evidence_density=evidence_density,
                m1_confirmed=m1_confirmed,
                m1_event=m1_event,
                timeframe_alignment=alignment,
            )

        if side_value < 0:
            if not m1_confirmed:
                return self._wait(
                    analysis,
                    "Bearish directional bias exists, but M1 confirmation "
                    "has not been established.",
                    alignment,
                )

            if "bullish" in m1_event.lower():
                return self._wait(
                    analysis,
                    "Higher-timeframe bias is bearish, but M1 structure "
                    "is currently bullish.",
                    alignment,
                )

            return TradingDecision(
                action="SHORT",
                side="SHORT",
                confidence=global_confidence,
                reason=(
                    "Bearish evidence is sufficiently aligned and "
                    "lower-timeframe confirmation is present."
                ),
                global_bias=global_bias,
                global_confidence=global_confidence,
                agreement_score=agreement_score,
                evidence_density=evidence_density,
                m1_confirmed=m1_confirmed,
                m1_event=m1_event,
                timeframe_alignment=alignment,
            )

        return self._wait(
            analysis,
            "No clear directional edge.",
            alignment,
        )

    def _wait(
        self,
        analysis: Dict[str, Any],
        reason: str,
        alignment: Dict[str, Any],
    ) -> TradingDecision:

        global_data = analysis.get("global", {})
        m1 = analysis.get("m1_confirmation", {})

        return TradingDecision(
            action="WAIT",
            side=None,
            confidence=float(global_data.get("confidence", 0.0)),
            reason=reason,
            global_bias=float(
                global_data.get("combined_bias", 0.0)
            ),
            global_confidence=float(
                global_data.get("confidence", 0.0)
            ),
            agreement_score=float(
                global_data.get("agreement_score", 0.0)
            ),
            evidence_density=float(
                global_data.get("evidence_density", 0.0)
            ),
            m1_confirmed=bool(
                m1.get("confirmed", False)
            ),
            m1_event=str(
                m1.get("event", "")
            ),
            timeframe_alignment=alignment,
        )
