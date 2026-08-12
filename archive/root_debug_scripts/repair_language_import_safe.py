from pathlib import Path
import shutil

path = Path("runtime/conversation/engine.py")

backup = path.with_suffix(".py.backup.language_import_safe")

shutil.copy(path, backup)

print("[BACKUP]", backup)

text = path.read_text()

import_line = "from core.communication.language_engine import LanguageEngine"

if import_line not in text:

    lines = text.splitlines()

    # Find the last top-level import line
    index = 0

    for i, line in enumerate(lines):
        if line.startswith("from ") or line.startswith("import "):
            index = i + 1

    lines.insert(index, import_line)

    text = "\n".join(lines)

    path.write_text(text)

    print("[PATCH] Added LanguageEngine import")

else:
    print("[INFO] Import already exists")

print("[DONE]")
