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


lines = path.read_text(
    encoding="utf-8"
).splitlines()


fixed = []

inside_init = False


for line in lines:

    if line.startswith(
        "    def __init__(self):"
    ):
        inside_init = True
        fixed.append(line)
        continue


    if inside_init:

        if (
            line.startswith("    def ")
            and not line.startswith(
                "    def __init__"
            )
        ):
            inside_init = False


    if inside_init and line.strip():

        if not line.startswith("        "):

            line = (
                "        "
                + line.strip()
            )


    fixed.append(line)


path.write_text(
    "\n".join(fixed) + "\n",
    encoding="utf-8"
)


print(
    "[FIXED] engine indentation normalization"
)
