from core.memory.context_manager import ContextManager


class DialogueMemory:


    def __init__(
        self,
        context=None
    ):

        self.context = (
            context
            or
            ContextManager()
        )


    def remember_turn(
        self,
        speaker,
        message
    ):

        return self.context.add(
            "short_term",
            {
                "speaker":
                    speaker,

                "message":
                    message
            },
            importance=0.3
        )


    def store_insight(
        self,
        insight
    ):

        return self.context.add(
            "long_term",
            insight,
            importance=0.8
        )
