from pathlib import Path
import shutil

path = Path("runtime/conversation/engine.py")

backup = path.with_suffix(".py.backup.import_block_fixed")

shutil.copy(path, backup)

print("[BACKUP]", backup)

text = path.read_text()

bad = """from core.cognitive_os.adaptive_orchestrator import (
from core.communication.language_engine import LanguageEngine

    AdaptiveGroundedOrchestrator
)"""

good = """from core.cognitive_os.adaptive_orchestrator import (
    AdaptiveGroundedOrchestrator
)

from core.communication.language_engine import LanguageEngine"""

if bad in text:
    text = text.replace(bad, good)
    path.write_text(text)
    print("[PATCH] Fixed import block")
else:
    print("[INFO] Corrupted block not found")

print("[DONE]")
