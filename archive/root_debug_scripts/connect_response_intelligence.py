from pathlib import Path


path = Path(
    "runtime/conversation/engine.py"
)


text = path.read_text(
    encoding="utf-8"
)


if "ResponseIntelligence" not in text:

    text = text.replace(
        "from core.cognitive_os.adaptive_orchestrator import (",
        """
from core.communication.response_intelligence import (
    ResponseIntelligence
)

from core.cognitive_os.adaptive_orchestrator import (
"""
    )


    text = text.replace(
        "self.orchestrator = (",
        """
self.response_intelligence = (
            ResponseIntelligence()
        )

        self.orchestrator = (
"""
    )


text = text.replace(
"""
        response = trace.get(
            "response"
        )

        if response:

            return response
""",
"""
        response = (
            self.response_intelligence
            .generate(trace)
        )

        return response
"""
)


path.write_text(
    text,
    encoding="utf-8"
)


print(
    "[CONNECTED] Response Intelligence"
)
