from core.conversation.dialogue_memory import DialogueMemory
from core.conversation.response_formatter import ResponseFormatter
from core.cognition.human_signal_extractor import HumanSignalExtractor


class ConversationManager:


    def __init__(
        self,
        memory=None
    ):

        self.memory = (
            memory
            or
            DialogueMemory()
        )

        self.formatter = (
            ResponseFormatter()
        )

        self.extractor = (
            HumanSignalExtractor()
        )


    def receive(
        self,
        message
    ):

        self.memory.remember_turn(
            "physical_todd",
            message
        )


        return {

            "received":
                True,

            "message":
                message,

            "signals":
                self.extractor.extract(
                    message
                ),

            "next_action":
                "store_and_validate"

        }


    def respond(
        self,
        message,
        confidence=0.5
    ):

        self.memory.remember_turn(
            "digital_todd",
            message
        )


        return self.formatter.format(
            message,
            confidence
        )
