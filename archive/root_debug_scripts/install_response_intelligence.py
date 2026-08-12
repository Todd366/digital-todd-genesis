from pathlib import Path


response_file = Path(
    "core/communication/response_intelligence.py"
)


response_file.parent.mkdir(
    parents=True,
    exist_ok=True
)


response_file.write_text(
'''
class ResponseIntelligence:


    def generate(self, trace):

        workspace = trace.get(
            "workspace",
            {}
        )

        intent = trace.get(
            "intent",
            "unknown"
        )

        confidence = workspace.get(
            "confidence",
            0
        )

        entities = workspace.get(
            "entities",
            []
        )

        concepts = workspace.get(
            "concepts",
            []
        )


        if intent == "knowledge_query":

            return (
                "I looked through my current knowledge "
                "and memory about this. "
                "I found "
                f"{len(entities)} relevant entities "
                "and supporting information. "
                "I am still separating stored information "
                "from verified knowledge as I learn."
            )


        if intent == "greeting":

            return (
                "Hey Todd. I'm here. "
                "I am connected to my cognitive system "
                "and ready to continue learning through "
                "our conversations."
            )


        if len(concepts) == 0:

            return (
                "I'm here. "
                "I didn't extract much information "
                "from that message yet, but I'm listening."
            )


        return (
            "I understand. "
            "I processed what you shared and updated "
            "my current understanding. "
            f"My confidence for this interpretation is "
            f"{confidence:.0%}."
        )
''',
encoding="utf-8"
)


print(
    "[CREATED] Response Intelligence Layer"
)
