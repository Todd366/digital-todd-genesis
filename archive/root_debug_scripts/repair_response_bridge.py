from pathlib import Path
import shutil
from datetime import datetime


path = Path(
    "runtime/conversation/engine.py"
)


backup = (
    str(path)
    + ".backup."
    + datetime.now().strftime("%Y%m%d_%H%M%S")
)

shutil.copy2(
    path,
    backup
)

print("[BACKUP]", backup)


text = path.read_text(
    encoding="utf-8"
)


bad = """self.response_intelligence = (
            ResponseIntelligence()
        )

        self.orchestrator = (
"""


good = """        self.response_intelligence = (
            ResponseIntelligence()
        )

        self.orchestrator = (
"""


if bad in text:

    text = text.replace(
        bad,
        good
    )

    print(
        "[FIXED] Constructor indentation"
    )

else:

    print(
        "[INFO] Broken block not found, checking alternate"
    )


path.write_text(
    text,
    encoding="utf-8"
)


print(
    "[DONE]"
)
