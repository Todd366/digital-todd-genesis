from pathlib import Path
import shutil

path = Path("runtime/conversation/engine.py")

backup = path.with_suffix(".py.backup.language_import")

shutil.copy(path, backup)

print("[BACKUP]", backup)

text = path.read_text()

if "LanguageEngine" in text and "from core.communication.language_engine import LanguageEngine" not in text:

    lines = text.splitlines()

    insert_index = 0

    for i, line in enumerate(lines):
        if line.startswith("from ") or line.startswith("import "):
            insert_index = i + 1

    lines.insert(
        insert_index,
        "from core.communication.language_engine import LanguageEngine"
    )

    text = "\n".join(lines)

    path.write_text(text)

    print("[PATCH] LanguageEngine import added")

else:
    print("[INFO] Import already present")

print("[DONE]")
