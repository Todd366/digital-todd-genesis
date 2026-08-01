from pathlib import Path
import shutil

path = Path("runtime/conversation/engine.py")

backup = path.with_suffix(".py.backup.language_engine")

shutil.copy(path, backup)

print("[BACKUP]", backup)


text = path.read_text()


if "from core.communication.language_engine import LanguageEngine" not in text:

    text = text.replace(
        "from core.communication.response_intelligence import ResponseIntelligence",
        """from core.communication.response_intelligence import ResponseIntelligence
from core.communication.language_engine import LanguageEngine"""
    )


needle = """self.response_synthesizer = (
            ResponseSynthesizer()
        )
"""

insert = """self.response_synthesizer = (
            ResponseSynthesizer()
        )

        self.language_engine = (
            LanguageEngine()
        )
"""


if "self.language_engine =" not in text:

    text = text.replace(
        needle,
        insert
    )

    print("[PATCH] LanguageEngine connected")

else:
    print("[INFO] LanguageEngine already exists")


path.write_text(text)

print("[DONE]")
