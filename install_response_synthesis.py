from pathlib import Path


module = Path(
    "core/conversation/response_synthesizer.py"
)


module.parent.mkdir(
    parents=True,
    exist_ok=True
)


module.write_text(
'''
class ResponseSynthesizer:


    def synthesize(self, trace):

        text = trace.get(
            "input",
            ""
        ).lower()


        workspace = trace.get(
            "workspace",
            {}
        )


        confidence = workspace.get(
            "confidence",
            0
        )


        memories = workspace.get(
            "evidence",
            []
        )


        entities = workspace.get(
            "entities",
            []
        )


        # -----------------------------
        # GREETINGS
        # -----------------------------

        if any(
            word in text
            for word in [
                "hi",
                "hello",
                "hey",
                "hihi"
            ]
        ):

            return (
                "Hey Todd. "
                "I'm here. "
                "Digital Todd Genesis is online "
                "and ready to continue building "
                "and learning with you."
            )


        # -----------------------------
        # IDENTITY
        # -----------------------------

        if (
            "who are you" in text
            or "who is this" in text
            or "what are you" in text
        ):

            return (
                "I'm Digital Todd Genesis. "
                "I'm the cognitive system you're building. "
                "My current architecture includes "
                "persistent memory, knowledge storage, "
                "reasoning, reflection, metacognition, "
                "and adaptive learning."
            )


        # -----------------------------
        # PURPOSE
        # -----------------------------

        if (
            "purpose" in text
            or "why are you" in text
            or "what is your goal" in text
        ):

            return (
                "My current purpose is to become a "
                "persistent cognitive system that can "
                "process information, learn from "
                "experience, preserve knowledge, "
                "and improve through reflection."
            )


        # -----------------------------
        # HISTORY / MEMORY
        # -----------------------------

        if (
            "history" in text
            or "what do you know about us" in text
            or "what do you remember" in text
        ):

            return (
                "I know that Todd is the creator of "
                "Digital Todd Genesis. "
                "The project is focused on building "
                "a cognitive architecture with memory, "
                "reasoning, learning, and self-correction."
            )


        # -----------------------------
        # UNKNOWN
        # -----------------------------

        if not memories:

            return (
                "I'm listening, Todd. "
                "I don't have enough context yet "
                "to answer that properly, but I can "
                "learn from the information you provide."
            )


        return (
            "I understand. "
            "I processed that through my cognitive "
            "architecture and updated my current "
            "understanding."
        )
''',
encoding="utf-8"
)


print(
    "[CREATED] Response Synthesizer"
)
