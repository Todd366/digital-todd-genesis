from pathlib import Path
import shutil

path = Path("runtime/conversation/engine.py")

backup = path.with_suffix(".py.backup.constructor_fix")

shutil.copy(path, backup)

print("[BACKUP]", backup)


text = path.read_text()


if "ResponseSynthesizer" not in text:
    text = text.replace(
        "from core.communication.response_intelligence import ResponseIntelligence",
        """from core.communication.response_intelligence import ResponseIntelligence
from core.conversation.response_synthesizer import ResponseSynthesizer
from core.communication.language_engine import LanguageEngine"""
    )


marker = """self.response_intelligence = (
"""

if marker in text and "self.response_synthesizer =" not in text:

    text = text.replace(
        marker,
        """self.response_synthesizer = (
            ResponseSynthesizer()
        )

        self.language_engine = (
            LanguageEngine()
        )

        self.response_intelligence = (
"""
    )

    print("[PATCH] Constructor modules attached")

else:
    print("[INFO] Constructor already patched")


path.write_text(text)

print("[DONE]")
