from pathlib import Path

src = Path("phase_2_runtime_truth_audit.py")
dst = Path("phase_2_runtime_truth_audit.py.repaired")

lines = src.read_text(encoding="utf-8").splitlines()

SECTION_HEADINGS = {
    "CONFIGURATION",
    "UTILITIES",
    "AST EXTRACTION",
    "RUNTIME ENTRYPOINT ANALYSIS",
    "RUNTIME IMPORT TRACE",
    "CONSTRUCTOR TRACE",
    "CALL SURFACE",
    "PRODUCTION PATH",
    "COMPONENT STATUS",
    "TRADING PATH",
    "RESPONSE PATH",
    "COGNITIVE PATH",
    "PERSISTENCE PATH",
    "REPORT GENERATION",
    "MAIN AUDIT",
    "SOURCE INVENTORY",
    "STATIC MODULE CONNECTIVITY",
}

out = []

# Each entry represents a Python block at a particular indentation level.
# Examples: function, if, try, for, while, with, class.
stack = []

def depth():
    return len(stack)

def is_function(s):
    return s.startswith(("def ", "async def "))

def is_class(s):
    return s.startswith("class ")

def is_control(s):
    return s.startswith((
        "if ",
        "for ",
        "async for ",
        "while ",
        "with ",
        "async with ",
        "try:",
    ))

def is_except(s):
    return s.startswith("except")

def is_finally(s):
    return s == "finally:"

def is_else(s):
    return s == "else:" or s.startswith("elif ")

def opens_block(s):
    return s.endswith(":")

def write(level, text):
    out.append("    " * level + text)

for raw in lines:
    s = raw.strip()

    if not s:
        out.append("")
        continue

    # Correct malformed future import.
    if s == "from future import annotations":
        s = "from __future__ import annotations"

    # Section headings.
    if s in SECTION_HEADINGS:
        write(0, "# " + s)
        stack.clear()
        continue

    # Separators.
    if s in {
        "============================================================",
        "---------------------------------------------------------------------------",
    }:
        write(0, "# " + s)
        continue

    # Shebang.
    if s.startswith("#!"):
        write(0, s)
        continue

    # Imports are top-level.
    if s.startswith(("from ", "import ")):
        stack.clear()
        write(0, s)
        continue

    # Comments.
    if s.startswith("#"):
        write(depth(), s)
        continue

    # New top-level function/class.
    if is_function(s) or is_class(s):
        stack.clear()
        write(0, s)

        if opens_block(s):
            stack.append(
                "function" if is_function(s) else "class"
            )

        continue

    # except aligns with its corresponding try.
    if is_except(s):
        if stack and stack[-1] == "try":
            stack.pop()

        write(depth(), s)

        if opens_block(s):
            stack.append("except")

        continue

    # finally aligns with try/except.
    if is_finally(s):
        if stack and stack[-1] in {"try", "except"}:
            stack.pop()

        write(depth(), s)

        if opens_block(s):
            stack.append("finally")

        continue

    # else/elif aligns with if.
    if is_else(s):
        if stack and stack[-1] == "if":
            stack.pop()

        write(depth(), s)

        if opens_block(s):
            stack.append("if")

        continue

    # Normal line.
    write(depth(), s)

    # Open a new block.
    if opens_block(s):
        if s.startswith("if "):
            stack.append("if")
        elif s.startswith(("for ", "async for ")):
            stack.append("for")
        elif s.startswith("while "):
            stack.append("while")
        elif s.startswith(("with ", "async with ")):
            stack.append("with")
        elif s == "try:":
            stack.append("try")
        elif s.startswith("except"):
            stack.append("except")
        elif s == "finally:":
            stack.append("finally")
        elif s.startswith("class "):
            stack.append("class")
        elif s.startswith(("def ", "async def ")):
            stack.append("function")
        else:
            # Generic colon block.
            stack.append("block")

dst.write_text(
    "\n".join(out) + "\n",
    encoding="utf-8",
)

print(f"Wrote {dst}")
