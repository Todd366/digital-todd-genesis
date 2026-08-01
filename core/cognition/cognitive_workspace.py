from datetime import datetime, timezone


class CognitiveWorkspace:
    """
    Shared cognitive state container.

    Collects observations from all Digital Todd modules
    without modifying their internal logic.
    """

    def __init__(self, user_input):

        self.data = {
            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "user_input":
                user_input,

            "modules": {},

            "reasoning": {},

            "trading": {},

            "evidence": [],

            "summary": {}
        }


    def add_module_output(
        self,
        name,
        output
    ):

        self.data["modules"][name] = output


        if name == "adaptive_orchestrator":

            self.data["reasoning"] = output


        if name == "trading_brain":

            self.data["trading"] = output


    def build_model_context(self):

        return {
            "user_input":
                self.data["user_input"],

            "reasoning_state":
                {
                    "confidence":
                        self.data
                        .get("reasoning", {})
                        .get("metacognition", {})
                        .get("confidence"),

                    "uncertainty":
                        self.data
                        .get("reasoning", {})
                        .get("metacognition", {})
                        .get("uncertainty")
                },

            "trading":
                self.data.get(
                    "trading",
                    {}
                ),

            "active_modules":
                list(
                    self.data["modules"].keys()
                ),

            "module_outputs":
                self.data["modules"]
        }
