from pathlib import Path
import shutil

path = Path("runtime/conversation/engine.py")

backup = path.with_suffix(".py.backup.trading")

shutil.copy(path, backup)

print("[BACKUP]", backup)

text = path.read_text()


if "TradingIntelligence" not in text:

    text = text.replace(
        "from core.communication.language_engine import LanguageEngine",
        """from core.communication.language_engine import LanguageEngine
from core.intelligence.trading_intelligence import TradingIntelligence"""
    )


    text = text.replace(
        "self.language_engine = (",
        """self.trading_intelligence = (
            TradingIntelligence()
        )

        self.language_engine = ("""
    )


    path.write_text(text)

    print("[PATCH] Trading Intelligence connected")

else:

    print("[INFO] Trading Intelligence already connected")

print("[DONE]")
