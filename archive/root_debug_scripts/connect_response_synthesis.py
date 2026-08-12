from pathlib import Path


path = Path(
    "runtime/conversation/engine.py"
)


text = path.read_text(
    encoding="utf-8"
)


if "ResponseSynthesizer" not in text:

    text = text.replace(
        "from core.communication.response_intelligence import (",
        """
from core.conversation.response_synthesizer import (
    ResponseSynthesizer
)

from core.communication.response_intelligence import (
"""
    )


    text = text.replace(
        "self.response_intelligence = (",
        """
self.response_synthesizer = (
            ResponseSynthesizer()
        )

        self.response_intelligence = (
"""
    )


old = """
response = (
            self.response_intelligence
            .generate(trace)
        )

        return response
"""


new = """
response = (
            self.response_synthesizer
            .synthesize(trace)
        )

        return response
"""


if old in text:

    text = text.replace(
        old,
        new
    )


path.write_text(
    text,
    encoding="utf-8"
)


print(
    "[CONNECTED] Response Synthesizer"
)
