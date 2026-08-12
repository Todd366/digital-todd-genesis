from pathlib import Path
import shutil
from datetime import datetime


TARGET = Path(
    "runtime/conversation/engine.py"
)


def backup(path):

    backup_name = (
        str(path)
        + ".backup."
        + datetime.now()
        .strftime("%Y%m%d_%H%M%S")
    )

    shutil.copy2(
        path,
        backup_name
    )

    print(
        f"[BACKUP] {backup_name}"
    )


def patch():

    if not TARGET.exists():

        raise FileNotFoundError(
            TARGET
        )


    backup(TARGET)

    text = TARGET.read_text(
        encoding="utf-8"
    )


    # Add import

    if (
        "AdaptiveGroundedOrchestrator"
        not in text
    ):

        text = text.replace(
            "from core.cognitive_state import CognitiveStateStore\n",
            """
from core.cognitive_state import CognitiveStateStore

from core.cognitive_os.adaptive_orchestrator import (
    AdaptiveGroundedOrchestrator
)
"""
        )


    # Replace constructor

    old_init = """
    def __init__(self):

        self.ledger = CognitiveLedger(
            "data/cognitive_ledger/runtime_ledger.jsonl"
        )

        self.states = CognitiveStateStore(
            "data/cognitive_state/states.jsonl"
        )

        self.history: List[str] = []
"""


    new_init = """
    def __init__(self):

        self.orchestrator = (
            AdaptiveGroundedOrchestrator()
        )

        self.ledger = CognitiveLedger(
            "data/cognitive_ledger/runtime_ledger.jsonl"
        )

        self.states = CognitiveStateStore(
            "data/cognitive_state/states.jsonl"
        )

        self.history: List[str] = []
"""


    if old_init in text:

        text = text.replace(
            old_init,
            new_init
        )

        print(
            "[PATCH] Orchestrator injected"
        )


    # Insert cognitive bridge

    marker = """
    def answer(
        self,
        message: str
    ):
"""


    bridge = """
    def cognitive_response(
        self,
        message: str
    ):

        trace = (
            self.orchestrator
            .cycle(message)
        )

        response = trace.get(
            "response"
        )

        if response:

            return response


        workspace = trace.get(
            "workspace",
            {}
        )

        return (
            "Cognitive cycle completed.\\n\\n"
            f"Confidence: "
            f"{workspace.get('confidence')}\\n"
            f"Uncertainty: "
            f"{workspace.get('uncertainty')}"
        )


"""


    if (
        "def cognitive_response("
        not in text
    ):

        text = text.replace(
            marker,
            bridge + marker
        )

        print(
            "[PATCH] Cognitive bridge added"
        )


    # Route answer through cognition

    old_route = """
        self.remember_conversation(
            message
        )

        text = message.lower().strip()
"""


    new_route = """
        self.remember_conversation(
            message
        )

        if message.lower().strip() not in {
            "exit",
            "quit"
        }:

            return self.cognitive_response(
                message
            )

        text = message.lower().strip()
"""


    if old_route in text:

        text = text.replace(
            old_route,
            new_route
        )

        print(
            "[PATCH] Conversation routed into cognition"
        )


    TARGET.write_text(
        text,
        encoding="utf-8"
    )

    print(
        "[COMPLETE] Conversation bridge installed"
    )


if __name__ == "__main__":

    patch()

