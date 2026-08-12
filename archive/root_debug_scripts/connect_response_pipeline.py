from pathlib import Path
import shutil
from datetime import datetime

path = Path("runtime/conversation/engine.py")

backup = path.with_suffix(
    ".py.backup.response_pipeline"
)

shutil.copy(path, backup)

print("[BACKUP]", backup)


text = path.read_text()


if "response_synthesizer" not in text:

    text = text.replace(
        "self.response_intelligence = (",
        """self.response_synthesizer = (
            ResponseSynthesizer()
        )

        self.language_engine = (
            LanguageEngine()
        )

        self.response_intelligence = ("""
    )


old = """response = (
            self.response_intelligence
            .generate(trace)
        )

        return response
"""


new = """response = (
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
"""


if old in text:
    text = text.replace(old, new)
    print("[PATCH] Response synthesis pipeline connected")
else:
    print("[INFO] Target block not found")


path.write_text(text)

print("[DONE]")
