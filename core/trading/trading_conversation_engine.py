from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from core.trading.analysis_types import (
    ModuleFinding,
    TradingAnalysisContext,
)

from core.trading.digital_todd_trading_intelligence import (
    DigitalToddTradingIntelligence,
    TradingDecision,
)

from core.trading.trading_conversation import (
    TradingConversation,
)


# ============================================================
# CONVERSATIONAL INTELLIGENCE
# ============================================================

@dataclass
class ConversationIntent:
    """
    Represents Digital Todd's interpretation of Todd's message.
    """

    intent: str

    confidence: float = 1.0

    target_module: Optional[str] = None

    requested_action: Optional[str] = None

    raw_message: str = ""


@dataclass
class DecisionAuditEvent:
    """
    Immutable-style record of a meaningful thesis change.
    """

    previous_decision: str

    new_decision: str

    previous_confidence: float

    new_confidence: float

    reason: str

    trigger: str

    evidence: List[str] = field(
        default_factory=list
    )


@dataclass
class ConversationMemory:
    """
    Long-lived reasoning memory for one trading conversation.
    """

    questions_asked: List[str] = field(
        default_factory=list
    )

    challenges: List[str] = field(
        default_factory=list
    )

    answered_topics: List[str] = field(
        default_factory=list
    )

    known_arguments: List[str] = field(
        default_factory=list
    )

    unresolved_questions: List[str] = field(
        default_factory=list
    )

    audit_trail: List[DecisionAuditEvent] = field(
        default_factory=list
    )


class DigitalToddConversationEngine:
    """
    Higher-level conversational reasoning engine.

    This sits above:

        BSTM-X analytical faculties
                    ↓
        BSTMModuleAdapter
                    ↓
        DigitalToddTradingIntelligence
                    ↓
        TradingConversation
                    ↓
        DigitalToddConversationEngine

    The engine allows Todd to:

        - ask questions
        - challenge Digital Todd
        - request the strongest bullish case
        - request the strongest bearish case
        - ask what would change the thesis
        - ask for scenario analysis
        - provide new evidence
        - trigger reassessment

    Digital Todd can:

        - interpret conversational intent
        - explain evidence
        - defend the current thesis
        - acknowledge uncertainty
        - identify decision boundaries
        - revise the thesis when evidence changes
        - maintain an audit trail

    The engine does NOT bypass:

        - analytical modules
        - confirmation requirements
        - risk controls
    """

    name = (
        "Digital Todd Conversational Reasoning Engine"
    )

    def __init__(
        self,
        conversation: TradingConversation,
    ):

        self.conversation = conversation

        self.memory = ConversationMemory()

        self.intelligence = (
            DigitalToddTradingIntelligence()
        )

    # ========================================================
    # INTENT RECOGNITION
    # ========================================================

    def recognize_intent(
        self,
        message: str,
    ) -> ConversationIntent:
        """
        Determine Todd's conversational intent.

        This intentionally uses deterministic routing first.
        A future language model can replace this component
        without changing the rest of the architecture.
        """

        normalized = (
            message
            .strip()
            .lower()
        )

        # -----------------------------------------------
        # WHAT WOULD CHANGE YOUR MIND?
        # -----------------------------------------------

        if (
            "what would change"
            in normalized
            or "change your mind"
            in normalized
            or "what needs to happen"
            in normalized
        ):

            return ConversationIntent(
                intent="decision_boundary",
                raw_message=message,
            )

        # -----------------------------------------------
        # SCENARIO ANALYSIS
        # -----------------------------------------------

        if (
            "if "
            in normalized
            or "scenario"
            in normalized
            or "what if"
            in normalized
        ):

            return ConversationIntent(
                intent="scenario_analysis",
                raw_message=message,
            )

        # -----------------------------------------------
        # BULLISH CASE
        # -----------------------------------------------

        if (
            "bullish case"
            in normalized
            or "bullish argument"
            in normalized
            or "why bullish"
            in normalized
        ):

            return ConversationIntent(
                intent="bullish_case",
                raw_message=message,
            )

        # -----------------------------------------------
        # BEARISH CASE
        # -----------------------------------------------

        if (
            "bearish case"
            in normalized
            or "bearish argument"
            in normalized
            or "why bearish"
            in normalized
        ):

            return ConversationIntent(
                intent="bearish_case",
                raw_message=message,
            )

        # -----------------------------------------------
        # CONTRADICTIONS
        # -----------------------------------------------

        if (
            "contradiction"
            in normalized
            or "contradictions"
            in normalized
            or "conflict"
            in normalized
            or "disagree"
            in normalized
        ):

            return ConversationIntent(
                intent="contradictions",
                raw_message=message,
            )

        # -----------------------------------------------
        # CONFIRMATION
        # -----------------------------------------------

        if (
            "confirmation"
            in normalized
            or "confirm"
            in normalized
            or "what do you need"
            in normalized
        ):

            return ConversationIntent(
                intent="confirmation",
                raw_message=message,
            )

        # -----------------------------------------------
        # CURRENT DECISION
        # -----------------------------------------------

        if (
            "decision"
            in normalized
            or "stance"
            in normalized
            or "where do you stand"
            in normalized
            or "what do you think"
            in normalized
        ):

            return ConversationIntent(
                intent="current_decision",
                raw_message=message,
            )

        # -----------------------------------------------
        # WHY WAIT?
        # -----------------------------------------------

        if (
            "why wait"
            in normalized
            or "why are you waiting"
            in normalized
            or "why not buy"
            in normalized
            or "why not sell"
            in normalized
        ):

            return ConversationIntent(
                intent="explain_wait",
                raw_message=message,
            )

        # -----------------------------------------------
        # RISK
        # -----------------------------------------------

        if (
            "risk"
            in normalized
            or "danger"
            in normalized
            or "what could go wrong"
            in normalized
        ):

            return ConversationIntent(
                intent="risk_analysis",
                raw_message=message,
            )

        # -----------------------------------------------
        # DEFAULT
        # -----------------------------------------------

        return ConversationIntent(
            intent="challenge",
            confidence=0.50,
            raw_message=message,
        )

    # ========================================================
    # MODULE EVIDENCE
    # ========================================================

    def _module_summary(
        self,
        module_name: str,
    ) -> str:

        finding = (
            self.conversation.context.get_finding(
                module_name
            )
        )

        if finding is None:

            return (
                f"I don't have a usable finding "
                f"from {module_name}."
            )

        return (

            f"{module_name}: "
            f"{finding.direction} bias, "
            f"{finding.confidence:.0%} confidence. "
            f"{finding.summary}"

        )

    # ========================================================
    # DECISION BOUNDARY
    # ========================================================

    def decision_boundary(
        self,
    ) -> str:
        """
        Explain exactly what evidence would change
        Digital Todd's current thesis.
        """

        decision = (
            self.conversation.state.decision
        )

        if decision.decision == "WAIT":

            message = (

                "My current thesis is WAIT. "
                "The strongest path toward BUY would be "
                "clear bullish market structure, a meaningful "
                "liquidity confirmation, and sustained bullish "
                "order flow. The strongest path toward SELL "
                "would be bearish structural confirmation, "
                "a bearish liquidity event, and sustained "
                "selling pressure. Until one side establishes "
                "that confirmation, I remain in WAIT mode."

            )

        elif decision.decision == "BUY":

            message = (

                "My current thesis is BUY. "
                "I would reconsider that thesis if bullish "
                "structure failed, order flow materially "
                "reversed, or the market invalidated the "
                "setup's structural premise."

            )

        else:

            message = (

                "My current thesis is SELL. "
                "I would reconsider that thesis if bearish "
                "structure failed, buyers regained control "
                "of order flow, or the market invalidated "
                "the structural premise supporting the SELL."

            )

        self.memory.answered_topics.append(
            "decision_boundary"
        )

        return message

    # ========================================================
    # SCENARIO ANALYSIS
    # ========================================================

    def scenario_analysis(
        self,
        scenario: str,
    ) -> str:
        """
        Analyze a hypothetical scenario without
        pretending that the hypothetical has occurred.
        """

        normalized = (
            scenario
            .strip()
            .lower()
        )

        decision = (
            self.conversation.state.decision
        )

        # ------------------------------------------------
        # BULLISH SCENARIO
        # ------------------------------------------------

        if (
            "break structure"
            in normalized
            or "breaks structure"
            in normalized
            or "bullish structure"
            in normalized
        ):

            response = (

                "If bullish structure confirms and holds, "
                "that would materially strengthen the BUY "
                "case. I would then reassess the current "
                "WAIT thesis, especially if order flow also "
                "remains bullish. Structure confirmation "
                "would remove one of the biggest current "
                "uncertainties."

            )

        # ------------------------------------------------
        # BEARISH SCENARIO
        # ------------------------------------------------

        elif (
            "sell off"
            in normalized
            or "bearish structure"
            in normalized
            or "breaks down"
            in normalized
        ):

            response = (

                "If bearish structure confirms and selling "
                "pressure expands, the bearish case would "
                "strengthen significantly. I would reassess "
                "whether the current bullish lean has failed "
                "and whether a SELL thesis is justified."

            )

        # ------------------------------------------------
        # ORDER FLOW
        # ------------------------------------------------

        elif (
            "order flow"
            in normalized
        ):

            response = (

                "If order flow becomes strongly directional "
                "and remains aligned with market structure, "
                "that would materially increase confidence. "
                "If order flow reverses against the current "
                "structural bias, I would reduce confidence "
                "and reassess the thesis."

            )

        # ------------------------------------------------
        # DEFAULT
        # ------------------------------------------------

        else:

            response = (

                f"I'll treat that as a hypothetical, not "
                f"as confirmed market evidence. My current "
                f"decision remains {decision.decision}. "
                f"The key question is whether the scenario "
                f"changes structure, liquidity, or sustained "
                f"order flow enough to alter the evidence "
                f"balance."

            )

        return response

    # ========================================================
    # RISK ANALYSIS
    # ========================================================

    def risk_analysis(
        self,
    ) -> str:

        decision = (
            self.conversation.state.decision
        )

        if not decision.risks:

            return (

                "I don't currently have any explicit "
                "module-level risks recorded, but that "
                "doesn't mean the setup is risk-free."

            )

        return (

            "The main risks I'm carrying are: "

            + " ".join(
                decision.risks
            )

        )

    # ========================================================
    # THESIS DEFENCE
    # ========================================================

    def defend_thesis(
        self,
        challenge: str,
    ) -> str:
        """
        Defend the thesis using actual evidence.

        The defence explicitly acknowledges the opposing case.
        """

        decision = (
            self.conversation.state.decision
        )

        if decision.decision == "WAIT":

            return (

                "I agree that there is a bullish argument. "
                f"The bullish score is "
                f"{decision.bullish_score:.2f}, compared with "
                f"a bearish score of "
                f"{decision.bearish_score:.2f}. "
                "But my objection is not that the bullish "
                "case is invalid. My objection is that it "
                "isn't sufficiently confirmed. "
                "The strongest bullish evidence is coming "
                "from order flow and true-open positioning, "
                "while market structure and liquidity remain "
                "unconfirmed. That's why I'm defending WAIT "
                "rather than BUY."

            )

        if decision.decision == "BUY":

            return (

                "I'm defending BUY because the bullish "
                "evidence currently outweighs the bearish "
                "evidence and the required confirmation "
                "conditions have been met. "
                "That said, the BUY thesis remains invalid "
                "if the structural premise fails."

            )

        return (

            "I'm defending SELL because the bearish evidence "
            "currently outweighs the bullish evidence and "
            "the required confirmation conditions have been "
            "met. The thesis would be reconsidered if the "
            "structural premise or order-flow alignment fails."

        )

    # ========================================================
    # PROCESS TODD MESSAGE
    # ========================================================

    def respond(
        self,
        message: str,
    ) -> str:
        """
        Main conversational entry point.
        """

        self.memory.questions_asked.append(
            message
        )

        _CHALLENGE_MARKERS = (
            "why not",
            "but ",
            "disagree",
            "sure?",
            "confident?",
            "wrong",
            "doubt",
            "really?",
            "you sure",
            "isn't that",
            "shouldn't you",
        )

        normalized_fallback_check = message.strip().lower()

        is_challenge = any(
            marker in normalized_fallback_check
            for marker in _CHALLENGE_MARKERS
        )

        intent = (
            self.recognize_intent(
                message
            )
        )

        if intent.intent == (
            "decision_boundary"
        ):

            return self.decision_boundary()

        if intent.intent == (
            "scenario_analysis"
        ):

            return self.scenario_analysis(
                message
            )

        if intent.intent == (
            "bullish_case"
        ):

            return (
                self.conversation
                .explain_bullish_case()
            )

        if intent.intent == (
            "bearish_case"
        ):

            return (
                self.conversation
                .explain_bearish_case()
            )

        if intent.intent == (
            "contradictions"
        ):

            return (
                self.conversation
                .explain_contradictions()
            )

        if intent.intent == (
            "confirmation"
        ):

            return (
                self.conversation
                .explain_confirmation()
            )

        if intent.intent == (
            "explain_wait"
        ):

            return (
                self.conversation
                .explain_wait()
            )

        if intent.intent == (
            "current_decision"
        ):

            decision = (
                self.conversation.state.decision
            )

            return (

                f"My current decision is "
                f"{decision.decision} with "
                f"{decision.confidence:.0%} confidence. "
                f"{decision.rationale}"

            )

        if intent.intent == (
            "risk_analysis"
        ):

            return self.risk_analysis()

        self.memory.challenges.append(
            message
        )

        if is_challenge:

            return self.defend_thesis(
                message
            )

        decision = (
            self.conversation.state.decision
        )

        return (

            f"On this instrument, my current read is "
            f"{decision.decision} at "
            f"{decision.confidence:.0%} confidence. "
            f"{decision.rationale} "
            f"(Ask me for the bullish case, bearish case, "
            f"or what would change my mind if you want more "
            f"detail than that.)"

        )

    # ========================================================
    # REASSESSMENT WITH AUDIT TRAIL
    # ========================================================

    def reassess(
        self,
        new_context: TradingAnalysisContext,
        trigger: str,
    ) -> TradingDecision:
        """
        Reassess the market and record any thesis change.
        """

        previous = (
            self.conversation.state.decision
        )

        new_decision = (
            self.intelligence.analyze(
                new_context
            )
        )

        self.conversation.context = (
            new_context
        )

        self.conversation.state.decision = (
            new_decision
        )

        if (
            previous.decision
            != new_decision.decision
            or abs(
                previous.confidence
                - new_decision.confidence
            )
            >= 0.10
        ):

            event = DecisionAuditEvent(

                previous_decision=(
                    previous.decision
                ),

                new_decision=(
                    new_decision.decision
                ),

                previous_confidence=(
                    previous.confidence
                ),

                new_confidence=(
                    new_decision.confidence
                ),

                reason=(
                    new_decision.rationale
                ),

                trigger=trigger,

                evidence=(
                    new_decision.bullish_evidence
                    + new_decision.bearish_evidence
                ),

            )

            self.memory.audit_trail.append(
                event
            )

        self.conversation.state.revision_count += 1

        return new_decision

    # ========================================================
    # SNAPSHOT
    # ========================================================

    def snapshot(
        self,
    ) -> Dict[str, Any]:

        decision = (
            self.conversation.state.decision
        )

        return {

            "decision":
                decision.to_dict(),

            "memory": {

                "questions_asked":
                    list(
                        self.memory.questions_asked
                    ),

                "challenges":
                    list(
                        self.memory.challenges
                    ),

                "answered_topics":
                    list(
                        self.memory.answered_topics
                    ),

            },

            "audit_trail": [

                {

                    "previous_decision":
                        event.previous_decision,

                    "new_decision":
                        event.new_decision,

                    "previous_confidence":
                        event.previous_confidence,

                    "new_confidence":
                        event.new_confidence,

                    "reason":
                        event.reason,

                    "trigger":
                        event.trigger,

                    "evidence":
                        list(
                            event.evidence
                        ),

                }

                for event
                in self.memory.audit_trail

            ],

        }
