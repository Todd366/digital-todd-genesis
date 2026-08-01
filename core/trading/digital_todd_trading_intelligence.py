from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from core.trading.analysis_types import (
    ModuleFinding,
    TradingAnalysisContext,
)


@dataclass
class TradingDecision:
    """
    Final trading-intelligence decision produced by Digital Todd.

    BSTM-X modules provide evidence.
    Digital Todd interprets that evidence and owns the decision.
    """

    decision: str = "WAIT"

    confidence: float = 0.0

    bullish_score: float = 0.0

    bearish_score: float = 0.0

    bullish_evidence: List[str] = field(
        default_factory=list
    )

    bearish_evidence: List[str] = field(
        default_factory=list
    )

    contradictions: List[str] = field(
        default_factory=list
    )

    risks: List[str] = field(
        default_factory=list
    )

    required_confirmation: List[str] = field(
        default_factory=list
    )

    rationale: str = ""

    intelligence_owner: str = "Digital Todd"

    def to_dict(
        self,
    ) -> Dict[str, Any]:

        return {
            "decision": self.decision,
            "confidence": self.confidence,
            "bullish_score": self.bullish_score,
            "bearish_score": self.bearish_score,
            "bullish_evidence": list(
                self.bullish_evidence
            ),
            "bearish_evidence": list(
                self.bearish_evidence
            ),
            "contradictions": list(
                self.contradictions
            ),
            "risks": list(
                self.risks
            ),
            "required_confirmation": list(
                self.required_confirmation
            ),
            "rationale": self.rationale,
            "intelligence_owner": (
                self.intelligence_owner
            ),
        }


class DigitalToddTradingIntelligence:
    """
    Digital Todd's trading synthesis and decision layer.

    This class sits ABOVE the BSTM-X analytical faculties.

    The eight BSTM-X modules:
        - observe
        - analyze
        - provide evidence

    Digital Todd:
        - compares evidence
        - identifies agreement
        - identifies contradictions
        - weighs risk
        - evaluates confirmation
        - debates bullish and bearish cases
        - produces the final BUY / SELL / WAIT decision

    The modules do not own the final decision.
    Digital Todd does.
    """

    name = (
        "Digital Todd Trading Intelligence"
    )

    INTELLIGENCE_OWNER = "Digital Todd"

    # Module importance weights.
    #
    # These are intentionally not equal.
    # Structure and order flow carry more directional
    # significance than contextual modules.
    #
    # Risk management is treated separately as a gate.

    MODULE_WEIGHTS = {

        "psychological_levels": 0.80,

        "market_structure": 1.40,

        "order_flow": 1.25,

        "trend_line_liquidity": 1.00,

        "fair_value_gaps": 1.00,

        "true_open_close": 0.90,

        "quarterly_theory": 0.80,

    }

    # --------------------------------------------------
    # PUBLIC ENTRY POINT
    # --------------------------------------------------

    def analyze(
        self,
        context: TradingAnalysisContext,
    ) -> TradingDecision:
        """
        Interpret the complete BSTM-X analytical context.

        Returns a Digital Todd-owned trading decision.
        """

        bullish_score = 0.0

        bearish_score = 0.0

        bullish_evidence = []

        bearish_evidence = []

        contradictions = []

        risks = []

        # --------------------------------------------------
        # MODULE EVIDENCE SYNTHESIS
        # --------------------------------------------------

        for (
            module_name,
            finding,
        ) in context.findings.items():

            if module_name == (
                "risk_trade_management"
            ):
                continue

            if finding.status == "error":

                risks.append(
                    f"{module_name} failed to provide "
                    "reliable analysis."
                )

                continue

            if finding.status in (
                "unknown",
                "insufficient_data",
            ):

                risks.append(
                    f"{module_name} has insufficient "
                    "data for reliable interpretation."
                )

                continue

            weight = self.MODULE_WEIGHTS.get(
                module_name,
                1.0,
            )

            confidence = max(
                0.0,
                min(
                    1.0,
                    float(
                        finding.confidence
                    ),
                ),
            )

            contribution = (
                weight
                * confidence
            )

            if finding.direction == (
                "bullish"
            ):

                bullish_score += (
                    contribution
                )

                bullish_evidence.extend(
                    [
                        (
                            f"[{module_name}] "
                            f"{evidence}"
                        )
                        for evidence
                        in finding.evidence
                    ]
                )

            elif finding.direction == (
                "bearish"
            ):

                bearish_score += (
                    contribution
                )

                bearish_evidence.extend(
                    [
                        (
                            f"[{module_name}] "
                            f"{evidence}"
                        )
                        for evidence
                        in finding.evidence
                    ]
                )

            if finding.risks:

                risks.extend(
                    [
                        (
                            f"[{module_name}] "
                            f"{risk}"
                        )
                        for risk
                        in finding.risks
                    ]
                )

        # --------------------------------------------------
        # DETECT CONTRADICTIONS
        # --------------------------------------------------

        directional_findings = [

            finding

            for name, finding
            in context.findings.items()

            if name != (
                "risk_trade_management"
            )

            and finding.status
            not in (
                "error",
                "unknown",
                "insufficient_data",
            )

            and finding.direction
            in (
                "bullish",
                "bearish",
            )

        ]

        bullish_modules = [

            finding.module

            for finding
            in directional_findings

            if finding.direction
            == "bullish"

        ]

        bearish_modules = [

            finding.module

            for finding
            in directional_findings

            if finding.direction
            == "bearish"

        ]

        if (
            bullish_modules
            and bearish_modules
        ):

            contradictions.append(

                (
                    "BSTM-X analytical faculties "
                    "are directionally divided."
                )

            )

            contradictions.append(

                (
                    "Bullish modules: "
                    + ", ".join(
                        bullish_modules
                    )
                )

            )

            contradictions.append(

                (
                    "Bearish modules: "
                    + ", ".join(
                        bearish_modules
                    )
                )

            )

        # --------------------------------------------------
        # DIGITAL TODD INTERNAL DEBATE
        # --------------------------------------------------

        total_score = (
            bullish_score
            + bearish_score
        )

        if total_score > 0:

            bullish_ratio = (
                bullish_score
                / total_score
            )

            bearish_ratio = (
                bearish_score
                / total_score
            )

        else:

            bullish_ratio = 0.0

            bearish_ratio = 0.0

        # --------------------------------------------------
        # REQUIRED CONFIRMATION
        # --------------------------------------------------

        required_confirmation = []

        market_structure = context.get_finding(
            "market_structure"
        )

        liquidity = context.get_finding(
            "trend_line_liquidity"
        )

        order_flow = context.get_finding(
            "order_flow"
        )

        # Structure confirmation.

        if (
            market_structure is None
            or market_structure.direction
            == "neutral"
            or market_structure.confidence
            < 0.50
        ):

            required_confirmation.append(
                (
                    "Clear market-structure "
                    "confirmation is required."
                )
            )

        # Liquidity confirmation.

        if (
            liquidity is None
            or liquidity.direction
            == "neutral"
            or liquidity.confidence
            < 0.50
        ):

            required_confirmation.append(
                (
                    "Liquidity sweep or clean "
                    "liquidity confirmation is required."
                )
            )

        # Order-flow confirmation.

        if (
            order_flow is None
            or order_flow.direction
            == "neutral"
            or order_flow.confidence
            < 0.50
        ):

            required_confirmation.append(
                (
                    "Directional order-flow confirmation "
                    "is required."
                )
            )

        # --------------------------------------------------
        # DETERMINE RAW DIRECTION
        # --------------------------------------------------

        if (
            bullish_score
            > bearish_score
        ):

            raw_direction = "BUY"

            directional_strength = (
                bullish_ratio
            )

        elif (
            bearish_score
            > bullish_score
        ):

            raw_direction = "SELL"

            directional_strength = (
                bearish_ratio
            )

        else:

            raw_direction = "WAIT"

            directional_strength = 0.0

        # --------------------------------------------------
        # DIGITAL TODD DECISION LOGIC
        # --------------------------------------------------

        # Default decision is WAIT.
        #
        # Directional evidence alone does not authorize
        # an execution.
        #
        # Digital Todd requires:
        #   1. Directional edge
        #   2. Minimum confidence
        #   3. Sufficient confirmation
        #   4. No overwhelming contradiction

        decision = "WAIT"

        if (
            raw_direction
            in (
                "BUY",
                "SELL",
            )
            and directional_strength
            >= 0.60
        ):

            if len(
                required_confirmation
            ) == 0:

                decision = (
                    raw_direction
                )

            else:

                decision = "WAIT"

        # --------------------------------------------------
        # CONFIDENCE
        # --------------------------------------------------

        confidence = (

            directional_strength

            * (

                1.0

                - min(

                    0.50,

                    len(
                        contradictions
                    )
                    * 0.10,

                )

            )

        )

        if decision == "WAIT":

            confidence = min(
                confidence,
                0.65,
            )

        # --------------------------------------------------
        # RATIONALE
        # --------------------------------------------------

        if decision == "BUY":

            rationale = (

                "Digital Todd identifies a bullish "
                "multi-module edge and sufficient "
                "confirmation for a BUY decision."

            )

        elif decision == "SELL":

            rationale = (

                "Digital Todd identifies a bearish "
                "multi-module edge and sufficient "
                "confirmation for a SELL decision."

            )

        else:

            if raw_direction == "BUY":

                rationale = (

                    "The broader evidence leans bullish, "
                    "but the continuation setup is not "
                    "sufficiently confirmed for execution. "
                    "Digital Todd remains in WAIT mode."

                )

            elif raw_direction == "SELL":

                rationale = (

                    "The broader evidence leans bearish, "
                    "but the continuation setup is not "
                    "sufficiently confirmed for execution. "
                    "Digital Todd remains in WAIT mode."

                )

            else:

                rationale = (

                    "The BSTM-X analytical faculties do "
                    "not currently establish a sufficiently "
                    "clear directional edge. "
                    "Digital Todd remains in WAIT mode."

                )

        return TradingDecision(

            decision=decision,

            confidence=confidence,

            bullish_score=bullish_score,

            bearish_score=bearish_score,

            bullish_evidence=(
                bullish_evidence
            ),

            bearish_evidence=(
                bearish_evidence
            ),

            contradictions=(
                contradictions
            ),

            risks=risks,

            required_confirmation=(
                required_confirmation
            ),

            rationale=rationale,

            intelligence_owner=(
                self.INTELLIGENCE_OWNER
            ),

        )


    # --------------------------------------------------
    # HUMAN-READABLE INTERNAL DEBATE
    # --------------------------------------------------

    def debate(
        self,
        context: TradingAnalysisContext,
    ) -> Dict[str, Any]:
        """
        Return an explicit bullish-vs-bearish
        internal debate representation.
        """

        decision = self.analyze(
            context
        )

        return {

            "bullish_argument": {

                "score":
                    decision.bullish_score,

                "evidence":
                    decision.bullish_evidence,

            },

            "bearish_argument": {

                "score":
                    decision.bearish_score,

                "evidence":
                    decision.bearish_evidence,

            },

            "contradictions":
                decision.contradictions,

            "risks":
                decision.risks,

            "decision":
                decision.decision,

            "confidence":
                decision.confidence,

            "rationale":
                decision.rationale,

            "required_confirmation":
                decision.required_confirmation,

            "intelligence_owner":
                decision.intelligence_owner,

        }
