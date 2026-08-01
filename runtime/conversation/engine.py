from __future__ import annotations

import re
from typing import List, Optional

from core.cognitive_ledger import CognitiveLedger

from core.cognitive_state import CognitiveStateStore



from core.conversation.response_synthesizer import (
    ResponseSynthesizer
)

from core.communication.response_intelligence import (

    ResponseIntelligence
)

from core.cognitive_os.adaptive_orchestrator import (
    AdaptiveGroundedOrchestrator
)

from core.communication.language_engine import LanguageEngine
from core.intelligence.trading_intelligence import TradingIntelligence
from core.intelligence.cognitive_router import CognitiveRouter
from core.intelligence.model_bridge import ModelBridge
from core.cognition.module_coordinator import (
    CognitiveModuleCoordinator
)

from core.cognition.cognitive_broadcast import (
    CognitiveBroadcast
)

from core.cognition.module_adapter import (
    CognitiveAdapter
)
from core.decision.trading_brain import TradingBrain


class ConversationEngine:

    def __init__(self):

        
        
        self.response_synthesizer = (
            ResponseSynthesizer()
        )

        self.router = (
            CognitiveRouter()
        )

        self.trading_intelligence = (
            TradingIntelligence()
        )

        self.model_bridge = (
            ModelBridge()
        )

        self.model_bridge.connect()

        self.cognitive_broadcast = CognitiveBroadcast()

        self.trading_brain = (
            TradingBrain()
        )

        self.language_engine = (
            LanguageEngine()
        )

        self.response_intelligence = (

            ResponseIntelligence()
        )

        self.orchestrator = (

            AdaptiveGroundedOrchestrator()
        )


        self.cognitive_broadcast.register(
            "adaptive_orchestrator",
            CognitiveAdapter(
                self.orchestrator
            )
        )

        self.cognitive_broadcast.register(
            "trading_brain",
            CognitiveAdapter(
                self.trading_brain
            )
        )

        self.cognitive_broadcast.register(
            "response_intelligence",
            CognitiveAdapter(
                self.response_intelligence
            )
        )

        self.cognitive_broadcast.register(
            "response_synthesizer",
            CognitiveAdapter(
                self.response_synthesizer
            )
        )

        self.module_coordinator = (
            CognitiveModuleCoordinator(
                router=self.router,
                trading_intelligence=(
                    self.trading_intelligence
                ),
                trading_brain=(
                    self.trading_brain
                ),
                orchestrator=(
                    self.orchestrator
                ),
                model_bridge=(
                    self.model_bridge
                ),
                response_intelligence=(
                    self.response_intelligence
                ),
                response_synthesizer=(
                    self.response_synthesizer
                ),
                language_engine=(
                    self.language_engine
                ),
            )
        )

        self.ledger = CognitiveLedger(
            "data/cognitive_ledger/runtime_ledger.jsonl"
        )

        self.states = CognitiveStateStore(
            "data/cognitive_state/states.jsonl"
        )

        self.history: List[str] = []

        # Stores the most recent live trading analysis
        # so follow-up questions can reference the
        # same analysis without losing conversational
        # context.
        self.last_trading_analysis = None


    def remember_conversation(
        self,
        message: str
    ):

        self.history.append(message)

        if len(self.history) > 20:

            self.history = self.history[-20:]


    def extract_subject(
        self,
        message: str
    ) -> Optional[str]:

        text = message.lower()

        known_subjects = []

        for entry in self.ledger.all_entries():

            if entry.subject:

                known_subjects.append(
                    entry.subject
                )

            if entry.context:

                known_subjects.append(
                    entry.context
                )


        for subject in known_subjects:

            if subject.lower() in text:

                return subject


        for state in self.states.all_states():

            if (
                state.subject
                and state.subject.lower() in text
            ):

                return state.subject


        return None


    def search_memory(
        self,
        message: str
    ):

        words = set(
            re.findall(
                r"\b[a-zA-Z0-9]+\b",
                message.lower()
            )
        )

        results = []

        for entry in self.ledger.all_entries():

            content_words = set(
                re.findall(
                    r"\b[a-zA-Z0-9]+\b",
                    entry.content.lower()
                )
            )

            overlap = words.intersection(
                content_words
            )

            if overlap:

                results.append(
                    (
                        len(overlap),
                        entry
                    )
                )


        results.sort(
            key=lambda x: x[0],
            reverse=True
        )

        return [
            entry
            for _, entry in results[:10]
        ]


    def search_states(
        self,
        message: str
    ):

        subject = self.extract_subject(
            message
        )

        if subject:

            state = self.states.latest_for(
                subject
            )

            if state:

                return [state]


        return []



    def build_model_prompt(
        self,
        message: str,
        trace: dict
    ):

        workspace = (
            trace.get(
                "workspace",
                {}
            )
            or
            trace.get(
                "broadcast",
                {}
            )
            .get(
                "workspace_data",
                {}
            )
            or {}
        )

        intent = trace.get(
            "intent",
            "unknown"
        )

        concepts = workspace.get(
            "concepts",
            []
        )

        entities = workspace.get(
            "entities",
            []
        )

        evidence = workspace.get(
            "evidence",
            []
        )

        trading = workspace.get(
            "trading",
            {}
        )

        reasoning = workspace.get(
            "reasoning_state",
            {}
        )


        cognitive_packet = {

            "identity":
                "Digital Todd Genesis",

            "user_input":
                message,

            "active_modules":
                workspace.get(
                    "active_modules",
                    []
                ),

            "reasoning":

                {
                    "confidence":
                        reasoning.get(
                            "confidence"
                        ),

                    "uncertainty":
                        reasoning.get(
                            "uncertainty"
                        )
                },


            "market_summary":

                trading.get(
                    "market_analysis",
                    {}
                ).get(
                    "signal",
                    {}
                ),


            "instruction":

                (
                    "Use this compressed cognitive state "
                    "to answer the user. "
                    "Combine reasoning and market intelligence."
                )
        }

        confidence = workspace.get(
            "confidence",
            0
        )

        uncertainty = workspace.get(
            "uncertainty",
            1
        )

        entity_names = [
            entity.get(
                "name",
                ""
            )
            for entity in entities
        ]

        evidence_text = [
            str(item.get(
                "content",
                item
            ))
            for item in evidence[:10]
        ]


        market = cognitive_packet.get(
            "market_summary",
            {}
        )

        packet_text = f"""

DIGITAL TODD INTERNAL COGNITIVE STATE

You already analysed this request internally.

Market:
Symbol: {market.get("symbol")}
Signal: {market.get("signal")}
Bias: {market.get("bias")}
Confidence: {market.get("confidence")}%
Current price: {market.get("price")}

Reasoning confidence:
{cognitive_packet.get("reasoning", {}).get("confidence")}

Required response:
Explain the analysis using the internal intelligence above.

Important:
The internal modules have already completed analysis.
The user does not need to provide additional market data.
Never say information is missing if the cognitive state contains analysis.
Do not contradict the market_summary.
Answer as Digital Todd Genesis presenting its own analysis.

Give:
1. Current market condition.
2. Signal and confidence.
3. Reasoning behind the signal.
4. Risk considerations.

"""


        return (
            (packet_text if intent == "trading_intelligence" else "") +
            "You are Digital Todd Genesis.\n\n"
            "Process the user's message using the "
            "available cognitive trace.\n\n"
            f"USER MESSAGE:\n{message}\n\n"
            f"INTENT:\n{intent}\n\n"
            f"CONCEPTS:\n{concepts}\n\n"
            f"ENTITIES:\n{entity_names}\n\n"
            f"EVIDENCE:\n{evidence_text}\n\n"
            f"COGNITIVE CONFIDENCE:\n{confidence}\n\n"
            f"COGNITIVE UNCERTAINTY:\n{uncertainty}\n\n"
            "Use the evidence provided. "
            "Do not invent unsupported facts. "
            "Distinguish known information from inference. "
            "If evidence is insufficient, state that clearly."
        )


    def cognitive_response(
        self,
        message: str
    ):

        trace = (
            self.orchestrator
            .cycle(message)
        )


        broadcast_trace = (
            self.cognitive_broadcast.broadcast(
                message,
                {
                    "history": self.history,
                    "source": "chat_interface"
                }
            )
        )

        trace["cognitive_broadcast"] = (
            broadcast_trace
        )

        # -------------------------------------------------
        # MODEL BRIDGE — LIVE RUNTIME INVOCATION
        # -------------------------------------------------

        model_prompt = self.build_model_prompt(
            message,
            {
                "trace": trace,

                "broadcast":
                    broadcast_trace,

                "workspace":
                    broadcast_trace.get(
                        "workspace_data",
                        {}
                    )
            }
        )

        model_response_raw = (
            self.model_bridge.generate(
                model_prompt
            )
        )

        model_response_text = (
            model_response_raw.get("response", "")
            if isinstance(model_response_raw, dict)
            else str(model_response_raw)
        )

        model_result = (
            self._clean_model_output(
                model_response_text
            )
        )

        trace["model_bridge"] = {
            "connected": self.model_bridge.connected,
            "model_name": self.model_bridge.model_name,
            "invoked": True,
            "prompt": model_prompt,
            "result": model_result,
            "clean": True
        }

        
        response = model_result

        if not response:

            response = (
                self.response_synthesizer
                .synthesize(trace)
            )

        if not response:

            response = (
                self.response_intelligence
                .generate(trace)
            )


        formatted = (
            self.language_engine
            .format(response)
        )

        return formatted.get(
            "message",
            response
        )


        workspace = trace.get(
            "workspace",
            {}
        )

        return (
            "Cognitive cycle completed.\n\n"
            f"Confidence: "
            f"{workspace.get('confidence')}\n"
            f"Uncertainty: "
            f"{workspace.get('uncertainty')}"
        )



    

    def _clean_model_output(self, text):

        if not text:
            return text

        markers = [
            "build      :",
            "available commands:",
            "using custom system prompt",
            "modalities :",
            "ftype      :",
            "model      :",
            ">"
        ]

        lines = text.splitlines()

        cleaned = []

        skipping = True

        for line in lines:

            if skipping:

                if any(m in line for m in markers):
                    continue

                if line.strip() == ">":
                    continue

                if (
                    line.startswith("██")
                    or line.startswith("▀▀")
                ):
                    continue

                skipping = False

            cleaned.append(line)

        return "\n".join(cleaned).strip()


    def trading_response(
            self,
            message: str
        ):
            """
            Route gold-related requests through the live
            TradingBrain pipeline and return a conversational
            market-analysis response.
            """

            try:

                result = self.trading_brain.evaluate(
                    "XAUUSD"
                )

                if not result.get("success"):

                    return (
                        "I couldn't complete the live gold "
                        "analysis. "
                        + str(
                            result.get(
                                "error",
                                "Unknown trading error."
                            )
                        )
                    )

                analysis = result.get(
                    "market_analysis",
                    {}
                )

                # Preserve the latest complete analysis
                # for conversational follow-up requests.
                self.last_trading_analysis = analysis

                market = analysis.get(
                    "market",
                    {}
                )

                technical = analysis.get(
                    "technical",
                    {}
                )

                signal = analysis.get(
                    "signal",
                    {}
                )

                signal_name = signal.get(
                    "signal",
                    "WAIT"
                )

                confidence = signal.get(
                    "confidence",
                    0
                )

                price = signal.get(
                    "price",
                    market.get(
                        "price",
                        "unknown"
                    )
                )

                entry = signal.get(
                    "entry"
                )

                stop_loss = signal.get(
                    "stop_loss"
                )

                take_profit_1 = signal.get(
                    "take_profit_1"
                )

                take_profit_2 = signal.get(
                    "take_profit_2"
                )

                trend = signal.get(
                    "bias",
                    technical.get(
                        "trend",
                        "unknown"
                    )
                )

                rsi = signal.get(
                    "rsi14"
                )

                ema20 = signal.get(
                    "ema20"
                )

                ema50 = signal.get(
                    "ema50"
                )

                atr = signal.get(
                    "atr14"
                )

                momentum = signal.get(
                    "momentum",
                    "unknown"
                )

                volatility = signal.get(
                    "volatility",
                    "unknown"
                )

                reasons = signal.get(
                    "reasons",
                    []
                )

                source = signal.get(
                    "source",
                    market.get(
                        "source",
                        "unknown"
                    )
                )

                timestamp = signal.get(
                    "timestamp",
                    market.get(
                        "timestamp",
                        "unknown"
                    )
                )

                response = (
                    "Gold market analysis — XAU/USD\n\n"
                    f"Signal: {signal_name}\n"
                    f"Confidence: {confidence}%\n"
                    f"Price: {price:.2f}\n"
                    f"Trend: {trend}\n"
                    f"Momentum: {momentum}\n"
                    f"Volatility: {volatility}\n\n"
                )

                if entry is not None:

                    response += (
                        f"Entry: {entry:.2f}\n"
                    )

                if stop_loss is not None:

                    response += (
                        f"Stop loss: {stop_loss:.2f}\n"
                    )

                if take_profit_1 is not None:

                    response += (
                        f"Take profit 1: "
                        f"{take_profit_1:.2f}\n"
                    )

                if take_profit_2 is not None:

                    response += (
                        f"Take profit 2: "
                        f"{take_profit_2:.2f}\n"
                    )

                response += "\nTechnical data:\n"

                if rsi is not None:

                    response += (
                        f"- RSI14: {rsi:.2f}\n"
                    )

                if ema20 is not None:

                    response += (
                        f"- EMA20: {ema20:.2f}\n"
                    )

                if ema50 is not None:

                    response += (
                        f"- EMA50: {ema50:.2f}\n"
                    )

                if atr is not None:

                    response += (
                        f"- ATR14: {atr:.2f}\n"
                    )

                if reasons:

                    response += "\nReasoning:\n"

                    for reason in reasons:

                        response += (
                            f"- {reason}\n"
                        )

                response += (
                    "\nData source: "
                    + str(source)
                    + "\n"
                    "Data timestamp: "
                    + str(timestamp)
                    + "\n\n"
                    "This is algorithmic market analysis, "
                    "not a guaranteed prediction or financial "
                    "advice."
                )

                return response

            except Exception as e:

                return (
                    "I couldn't complete the live gold "
                    "market analysis because the market "
                    "data or analysis pipeline returned "
                    "an error: "
                    + str(e)
                )


    def answer(
        self,
        message: str
    ):

        self.remember_conversation(
            message
        )

        text = message.lower().strip()

        # --------------------------------
        # LIVE GOLD TRADING REQUESTS
        # --------------------------------

        trading_terms = {
            "gold",
            "xau",
            "xauusd",
            "xau/usd",
            "gold price",
            "gold signal",
            "gold trade",
            "gold trading",
            "gold analysis",
            "gold market",
            "buy gold",
            "sell gold",
            "entry",
            "stop loss",
            "stop-loss",
            "take profit",
            "take-profit",
            "target",
            "targets",
            "trade setup",
            "trading setup",
            "signal",
        }

        trading_request = any(
            term in text
            for term in trading_terms
        )

        if trading_request:

            return self.trading_response(
                message
            )

        if text not in {
            "exit",
            "quit"
        }:

            return self.cognitive_response(
                message
            )

        text = message.lower().strip()


        # --------------------------------
        # GREETINGS
        # --------------------------------

        if text in {
            "hi",
            "hello",
            "hey",
            "hey digital todd",
            "hello digital todd",
        }:

            return (
                "Hello Todd. "
                "I'm here. "
                "What would you like to explore?"
            )


        # --------------------------------
        # MEMORY QUESTIONS
        # --------------------------------

        if (
            "what do you know" in text
            or "what do you remember" in text
            or "tell me about" in text
        ):

            states = self.search_states(
                message
            )

            memories = self.search_memory(
                message
            )

            if states:

                state = states[0]

                response = (
                    f"Based on my current cognitive state "
                    f"for {state.subject}, I understand that:\n\n"
                    f"{state.current_understanding}\n\n"
                    f"Epistemic status: "
                    f"{state.epistemic_status}\n"
                )

                if state.confidence is not None:

                    response += (
                        f"Confidence: "
                        f"{state.confidence:.2f}\n"
                    )

                if state.unresolved_questions:

                    response += (
                        "\nUnresolved questions:\n"
                    )

                    for question in (
                        state.unresolved_questions
                    ):

                        response += (
                            f"- {question}\n"
                        )

                return response


            if memories:

                response = (
                    "Here is what I currently "
                    "have in memory:\n\n"
                )

                for entry in memories[:5]:

                    response += (
                        f"- {entry.content}\n"
                    )

                return response


            return (
                "I don't currently have enough "
                "memory to answer that confidently."
            )


        # --------------------------------
        # WHY QUESTIONS
        # --------------------------------

        if text.startswith("why"):

            memories = self.search_memory(
                message
            )

            states = self.search_states(
                message
            )

            if states:

                state = states[0]

                return (
                    f"My current understanding is:\n\n"
                    f"{state.current_understanding}\n\n"
                    f"But I should distinguish "
                    f"between what I know and what "
                    f"I infer.\n\n"
                    f"My confidence is "
                    f"{state.confidence}.\n\n"
                    f"I would need additional evidence "
                    f"to explain the causal relationship "
                    f"with high confidence."
                )


            if memories:

                return (
                    "I found related memories, "
                    "but I do not yet have enough "
                    "reasoning capability to establish "
                    "a reliable causal explanation.\n\n"
                    "Relevant memory:\n"
                    + "\n".join(
                        f"- {e.content}"
                        for e in memories[:3]
                    )
                )


        # --------------------------------
        # UNCERTAINTY
        # --------------------------------

        if (
            "uncertain" in text
            or "don't know" in text
            or "not sure" in text
        ):

            return (
                "I am currently designed to preserve "
                "uncertainty rather than invent an answer.\n\n"
                "If I don't have enough evidence, "
                "I should say so."
            )


        # --------------------------------
        # FALLBACK MEMORY SEARCH
        # --------------------------------

        memories = self.search_memory(
            message
        )

        if memories:

            response = (
                "I found related information "
                "in my memory.\n\n"
            )

            for entry in memories[:3]:

                response += (
                    f"- {entry.content}\n"
                )

            response += (
                "\nI don't yet have a full "
                "language reasoning model, so "
                "I cannot reliably synthesize "
                "a deeper answer yet."
            )

            return response


        return (
            "I don't have enough information "
            "in my current memory to answer that.\n\n"
            "You can teach me about it, and "
            "I'll record the information."
        )