from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from core.trading.analysis_types import (
    TradingAnalysisContext,
)

from core.trading.digital_todd_trading_intelligence import (
    DigitalToddTradingIntelligence,
    TradingDecision,
)


@dataclass
class ConversationTurn:
    """
    One turn in the Todd <-> Digital Todd conversation.
    """

    speaker: str

    message: str

    category: str = "general"


@dataclass
class TradingConversationState:
    """
    Persistent conversational state for one market analysis.

    Digital Todd keeps:
        - current thesis
        - final decision
        - unresolved confirmations
        - contradictions
        - risks
        - conversation history
    """

    decision: TradingDecision

    history: List[ConversationTurn] = field(
        default_factory=list
    )

    thesis_status: str = "active"

    human_challenge_count: int = 0

    revision_count: int = 0


class TradingConversation:
    """
    Conversational interface between Todd and Digital Todd.

    This layer does not replace:
        - BSTM-X analytical modules
        - Multi-timeframe analysis
        - Digital Todd synthesis
        - Risk management

    It translates the analytical state into a natural
    conversation and allows Todd to question the reasoning.

    Todd can challenge the thesis.

    Digital Todd can explain, defend, or revise the thesis.

    The conversation itself does not bypass risk controls.
    """

    name = "Todd Digital Todd Trading Conversation"

    def __init__(
        self,
        context: TradingAnalysisContext,
        decision: TradingDecision | None = None,
    ):

        self.context = context

        self.intelligence = (
            DigitalToddTradingIntelligence()
        )

        if decision is None:

            decision = (
                self.intelligence.analyze(
                    context
                )
            )

        self.state = TradingConversationState(
            decision=decision
        )

    # --------------------------------------------------
    # CONVERSATION HISTORY
    # --------------------------------------------------

    def _record(
        self,
        speaker: str,
        message: str,
        category: str = "general",
    ) -> None:

        self.state.history.append(

            ConversationTurn(

                speaker=speaker,

                message=message,

                category=category,

            )

        )

    # --------------------------------------------------
    # MODULE LOOKUP
    # --------------------------------------------------

    def _finding(
        self,
        name: str,
    ) -> Any:

        return self.context.get_finding(
            name
        )

    # --------------------------------------------------
    # CURRENT THESIS
    # --------------------------------------------------

    def thesis(
        self,
    ) -> Dict[str, Any]:

        decision = self.state.decision

        return {

            "decision":
                decision.decision,

            "confidence":
                decision.confidence,

            "bullish_score":
                decision.bullish_score,

            "bearish_score":
                decision.bearish_score,

            "contradictions":
                list(
                    decision.contradictions
                ),

            "risks":
                list(
                    decision.risks
                ),

            "required_confirmation":
                list(
                    decision.required_confirmation
                ),

            "rationale":
                decision.rationale,

            "intelligence_owner":
                decision.intelligence_owner,

        }

    # --------------------------------------------------
    # OPENING MARKET BRIEF
    # --------------------------------------------------

    def opening_brief(
        self,
    ) -> str:

        decision = self.state.decision

        if decision.decision == "BUY":

            stance = (
                "I'm currently bullish enough "
                "to consider a BUY."
            )

        elif decision.decision == "SELL":

            stance = (
                "I'm currently bearish enough "
                "to consider a SELL."
            )

        else:

            stance = (
                "I'm currently in WAIT mode."
            )

        message = (

            f"Todd, I've completed the current "
            f"BSTM-X analysis. {stance} "
            f"My confidence is "
            f"{decision.confidence:.0%}. "
            f"{decision.rationale}"

        )

        if decision.required_confirmation:

            message += (

                " Before I would consider execution, "
                "I still need: "
                + "; ".join(
                    decision.required_confirmation
                )

            )

        self._record(
            "Digital Todd",
            message,
            "market_brief",
        )

        return message

    # --------------------------------------------------
    # WHY WAIT?
    # --------------------------------------------------

    def explain_wait(
        self,
    ) -> str:

        decision = self.state.decision

        if decision.decision != "WAIT":

            message = (

                f"I'm not currently in WAIT mode. "
                f"My current decision is "
                f"{decision.decision}."

            )

            self._record(
                "Digital Todd",
                message,
                "decision_explanation",
            )

            return message

        reasons = []

        if decision.required_confirmation:

            reasons.extend(
                decision.required_confirmation
            )

        if decision.contradictions:

            reasons.append(

                "The analytical faculties are "
                "not fully aligned."

            )

        if decision.risks:

            reasons.append(

                "There are unresolved analytical risks."

            )

        if not reasons:

            reasons.append(

                "The directional edge is not strong "
                "enough to justify execution."

            )

        message = (

            "I'm waiting because the evidence "
            "doesn't yet justify execution. "

            + " ".join(
                reasons
            )

        )

        self._record(
            "Digital Todd",
            message,
            "wait_explanation",
        )

        return message

    # --------------------------------------------------
    # BULLISH CASE
    # --------------------------------------------------

    def explain_bullish_case(
        self,
    ) -> str:

        decision = self.state.decision

        if not decision.bullish_evidence:

            message = (

                "I don't currently have a strong "
                "bullish evidence set."

            )

        else:

            message = (

                "The bullish case is based on: "

                + " ".join(

                    decision.bullish_evidence

                )

                + f" The combined bullish score is "
                f"{decision.bullish_score:.2f}."

            )

        self._record(
            "Digital Todd",
            message,
            "bullish_case",
        )

        return message

    # --------------------------------------------------
    # BEARISH CASE
    # --------------------------------------------------

    def explain_bearish_case(
        self,
    ) -> str:

        decision = self.state.decision

        if not decision.bearish_evidence:

            message = (

                "I don't currently have a strong "
                "bearish evidence set."

            )

        else:

            message = (

                "The bearish case is based on: "

                + " ".join(

                    decision.bearish_evidence

                )

                + f" The combined bearish score is "
                f"{decision.bearish_score:.2f}."

            )

        self._record(
            "Digital Todd",
            message,
            "bearish_case",
        )

        return message

    # --------------------------------------------------
    # CONTRADICTIONS
    # --------------------------------------------------

    def explain_contradictions(
        self,
    ) -> str:

        decision = self.state.decision

        if not decision.contradictions:

            message = (

                "I don't currently see a major "
                "directional contradiction "
                "between the active modules."

            )

        else:

            message = (

                "The main contradictions are: "

                + " ".join(

                    decision.contradictions

                )

            )

        self._record(
            "Digital Todd",
            message,
            "contradictions",
        )

        return message

    # --------------------------------------------------
    # REQUIRED CONFIRMATION
    # --------------------------------------------------

    def explain_confirmation(
        self,
    ) -> str:

        decision = self.state.decision

        if not decision.required_confirmation:

            message = (

                "I don't currently have any "
                "unresolved confirmation requirements."

            )

        else:

            message = (

                "Before I consider execution, "
                "I need: "

                + "; ".join(

                    decision.required_confirmation

                )

            )

        self._record(
            "Digital Todd",
            message,
            "confirmation",
        )

        return message

    # --------------------------------------------------
    # TODD CHALLENGE
    # --------------------------------------------------

    def challenge(
        self,
        question: str,
    ) -> str:
        """
        Todd challenges Digital Todd's thesis.

        This records the challenge and routes the question
        through a deterministic explanation layer.

        The challenge cannot directly override risk controls.
        """

        self._record(
            "Todd",
            question,
            "challenge",
        )

        self.state.human_challenge_count += 1

        normalized = (
            question
            .strip()
            .lower()
        )

        if (
            "why"
            in normalized
            and (
                "wait"
                in normalized
                or "waiting"
                in normalized
            )
        ):

            return self.explain_wait()

        if (
            "bullish"
            in normalized
            and (
                "why"
                in normalized
                or "case"
                in normalized
            )
        ):

            return self.explain_bullish_case()

        if (
            "bearish"
            in normalized
            and (
                "why"
                in normalized
                or "case"
                in normalized
            )
        ):

            return self.explain_bearish_case()

        if (
            "contradiction"
            in normalized
            or "conflict"
            in normalized
            or "disagree"
            in normalized
        ):

            return self.explain_contradictions()

        if (
            "confirmation"
            in normalized
            or "confirm"
            in normalized
            or "need"
            in normalized
        ):

            return self.explain_confirmation()

        if (
            "decision"
            in normalized
            or "stance"
            in normalized
            or "think"
            in normalized
        ):

            message = (

                f"My current decision is "
                f"{self.state.decision.decision} "
                f"with "
                f"{self.state.decision.confidence:.0%} "
                f"confidence. "
                f"{self.state.decision.rationale}"

            )

            self._record(
                "Digital Todd",
                message,
                "decision_explanation",
            )

            return message

        message = (

            "My current thesis remains "
            f"{self.state.decision.decision}. "
            "The evidence is not being overridden "
            "simply because the question challenges "
            "the thesis. If you want to change my "
            "assessment, we need new market evidence "
            "or a materially different interpretation "
            "of the existing evidence."

        )

        self._record(
            "Digital Todd",
            message,
            "challenge_response",
        )

        return message

    # --------------------------------------------------
    # REASSESSMENT
    # --------------------------------------------------

    def reassess(
        self,
        new_context: TradingAnalysisContext,
    ) -> TradingDecision:

        previous_decision = (
            self.state.decision.decision
        )

        self.context = new_context

        new_decision = (
            self.intelligence.analyze(
                new_context
            )
        )

        self.state.decision = (
            new_decision
        )

        self.state.revision_count += 1

        new_decision_name = (
            new_decision.decision
        )

        message = (

            f"I've reassessed the market. "
            f"My decision changed from "
            f"{previous_decision} to "
            f"{new_decision_name}. "
            f"{new_decision.rationale}"

        )

        self._record(
            "Digital Todd",
            message,
            "reassessment",
        )

        return new_decision

    # --------------------------------------------------
    # FULL CONVERSATION SNAPSHOT
    # --------------------------------------------------

    def snapshot(
        self,
    ) -> Dict[str, Any]:

        return {

            "state": {

                "thesis_status":
                    self.state.thesis_status,

                "human_challenge_count":
                    self.state.human_challenge_count,

                "revision_count":
                    self.state.revision_count,

            },

            "thesis":
                self.thesis(),

            "history": [

                {

                    "speaker":
                        turn.speaker,

                    "message":
                        turn.message,

                    "category":
                        turn.category,

                }

                for turn
                in self.state.history

            ],

        }
