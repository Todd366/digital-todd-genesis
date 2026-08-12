from pathlib import Path
import shutil

path = Path("runtime/conversation/engine.py")

backup = path.with_suffix(".py.backup.cognitive_router")

shutil.copy(path, backup)

print("[BACKUP]", backup)

text = path.read_text()


if "CognitiveRouter" not in text:

    text = text.replace(
        "from core.intelligence.trading_intelligence import TradingIntelligence",
        """from core.intelligence.trading_intelligence import TradingIntelligence
from core.intelligence.cognitive_router import CognitiveRouter"""
    )


    text = text.replace(
        "self.trading_intelligence = (",
        """self.router = (
            CognitiveRouter()
        )

        self.trading_intelligence = ("""
    )


    path.write_text(text)

    print("[PATCH] Cognitive Router connected")

else:

    print("[INFO] Cognitive Router already connected")


print("[DONE]")
