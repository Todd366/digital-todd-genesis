from __future__ import annotations

from typing import Any, Dict, Optional


class CognitiveModuleCoordinator:
    """
    Coordinates the major Digital Todd Genesis cognitive modules.

    The coordinator does not replace the individual modules.
    It determines which modules should participate in a
    conversation turn and combines their outputs into a
    unified cognitive trace.
    """

    def __init__(
        self,
        router=None,
        trading_intelligence=None,
        trading_brain=None,
        orchestrator=None,
        model_bridge=None,
        response_intelligence=None,
        response_synthesizer=None,
        language_engine=None,
    ):

        self.router = router
        self.trading_intelligence = (
            trading_intelligence
        )
        self.trading_brain = trading_brain
        self.orchestrator = orchestrator
        self.model_bridge = model_bridge
        self.response_intelligence = (
            response_intelligence
        )
        self.response_synthesizer = (
            response_synthesizer
        )
        self.language_engine = language_engine


    # --------------------------------------------------
    # DOMAIN DETECTION
    # --------------------------------------------------

    def detect_domains(
        self,
        message: str
    ) -> Dict[str, bool]:

        text = message.lower()

        trading_terms = {
            "gold",
            "xau",
            "xauusd",
            "xau/usd",
            "market",
            "trading",
            "trade",
            "signal",
            "entry",
            "stop loss",
            "stop-loss",
            "take profit",
            "take-profit",
            "target",
            "targets",
            "buy",
            "sell",
            "setup",
        }

        trading = any(
            term in text
            for term in trading_terms
        )

        gold = any(
            term in text
            for term in {
                "gold",
                "xau",
                "xauusd",
                "xau/usd",
            }
        )

        return {
            "trading": trading,
            "gold": gold,
        }


    # --------------------------------------------------
    # INTENT DETECTION
    # --------------------------------------------------

    def detect_intent(
        self,
        message: str,
        domains: Dict[str, bool]
    ) -> str:

        text = message.lower().strip()

        if text in {
            "hi",
            "hello",
            "hey",
            "hello digital todd",
            "hey digital todd",
        }:

            return "greeting"


        if (
            "what do you know" in text
            or "what do you remember" in text
            or "tell me about" in text
        ):

            return "memory_query"


        if (
            "why" in text
            and domains.get(
                "trading"
            )
        ):

            return "trading_explanation"


        if domains.get(
            "gold"
        ):

            if any(
                term in text
                for term in {
                    "refresh",
                    "update",
                    "current",
                    "latest",
                    "live",
                    "now",
                    "changed",
                }
            ):

                return "trading_live_analysis"


            if any(
                term in text
                for term in {
                    "entry",
                    "stop",
                    "stop loss",
                    "stop-loss",
                    "take profit",
                    "take-profit",
                    "target",
                    "targets",
                }
            ):

                return "trading_followup"


            return "trading_analysis"


        if domains.get(
            "trading"
        ):

            return "trading_analysis"


        return "general"


    # --------------------------------------------------
    # MODULE PARTICIPATION
    # --------------------------------------------------

    def determine_modules(
        self,
        intent: str,
        domains: Dict[str, bool]
    ):

        modules = []

        # The cognitive orchestrator participates
        # in every meaningful reasoning request.
        if intent != "greeting":

            modules.append(
                "adaptive_grounded_orchestrator"
            )


        if intent in {
            "general",
            "memory_query",
            "trading_analysis",
            "trading_live_analysis",
            "trading_followup",
            "trading_explanation",
        }:

            modules.append(
                "cognitive_router"
            )


        if domains.get(
            "trading"
        ):

            modules.append(
                "trading_intelligence"
            )


        if intent in {
            "trading_analysis",
            "trading_live_analysis",
        }:

            modules.append(
                "trading_brain"
            )


        if intent not in {
            "greeting",
        }:

            modules.append(
                "model_bridge"
            )


        modules.append(
            "response_intelligence"
        )

        modules.append(
            "response_synthesizer"
        )

        modules.append(
            "language_engine"
        )

        return modules


    # --------------------------------------------------
    # MODULE EXECUTION
    # --------------------------------------------------

    def execute(
        self,
        message: str,
        memory: Optional[Dict[str, Any]] = None,
        states: Optional[list] = None,
        previous_trading_analysis=None,
    ) -> Dict[str, Any]:

        domains = self.detect_domains(
            message
        )

        intent = self.detect_intent(
            message,
            domains
        )

        modules_used = self.determine_modules(
            intent,
            domains
        )

        trace: Dict[str, Any] = {

            "message":
                message,

            "intent":
                intent,

            "domains":
                domains,

            "modules_used":
                modules_used,

            "memory":
                memory or {},

            "states":
                states or [],

            "trading":
                None,

            "previous_trading_analysis":
                previous_trading_analysis,

            "orchestrator":
                None,

            "model":
                None,

            "response":
                None,

        }


        # ------------------------------------------
        # ADAPTIVE GROUNDED ORCHESTRATOR
        # ------------------------------------------

        if (
            "adaptive_grounded_orchestrator"
            in modules_used
            and self.orchestrator
        ):

            try:

                trace[
                    "orchestrator"
                ] = self.orchestrator.cycle(
                    message
                )

            except Exception as e:

                trace[
                    "orchestrator"
                ] = {
                    "error":
                        str(e)
                }


        # ------------------------------------------
        # TRADING INTELLIGENCE
        # ------------------------------------------

        if (
            "trading_intelligence"
            in modules_used
            and self.trading_intelligence
        ):

            try:

                trace[
                    "trading_intelligence"
                ] = {

                    "detected":
                        self.trading_intelligence.detect(
                            message
                        ),

                    "response":
                        self.trading_intelligence.respond(
                            message
                        ),

                }

            except Exception as e:

                trace[
                    "trading_intelligence"
                ] = {
                    "error":
                        str(e)
                }


        # ------------------------------------------
        # LIVE TRADING BRAIN
        # ------------------------------------------

        if (
            "trading_brain"
            in modules_used
            and self.trading_brain
        ):

            try:

                trace[
                    "trading"
                ] = self.trading_brain.evaluate(
                    "XAUUSD"
                )

            except Exception as e:

                trace[
                    "trading"
                ] = {

                    "success":
                        False,

                    "error":
                        str(e),

                }


        return trace


    # --------------------------------------------------
    # MODEL PROMPT CONTEXT
    # --------------------------------------------------

    def build_model_context(
        self,
        trace: Dict[str, Any]
    ) -> Dict[str, Any]:

        trading = trace.get(
            "trading"
        )

        return {

            "intent":
                trace.get(
                    "intent"
                ),

            "domains":
                trace.get(
                    "domains"
                ),

            "modules_used":
                trace.get(
                    "modules_used"
                ),

            "memory":
                trace.get(
                    "memory"
                ),

            "states":
                trace.get(
                    "states"
                ),

            "trading":
                trading,

            "previous_trading_analysis":
                trace.get(
                    "previous_trading_analysis"
                ),

            "orchestrator":
                trace.get(
                    "orchestrator"
                ),

        }
