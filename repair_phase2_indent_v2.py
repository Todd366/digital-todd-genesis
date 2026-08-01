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

# Python constructs that open a nested block.
BLOCK_OPENERS = (
    "def ",
    "async def ",
    "class ",
    "if ",
    "elif ",
    "else:",
    "for ",
    "async for ",
    "while ",
    "try:",
    "except",
    "finally:",
    "with ",
    "async with ",
)

# Constructs that close the current block before opening another.
DEDENT_BEFORE = (
    "elif ",
    "else:",
    "except",
    "finally:",
)

# Lines that are clearly top-level.
TOP_LEVEL = (
    "from __future__ ",
    "import ",
)

out = []
indent = 0
paren_depth = 0
bracket_depth = 0
brace_depth = 0

def current_depth():
    return paren_depth + bracket_depth + brace_depth

def is_block_opener(s):
    if s.startswith(("def ", "async def ", "class ")):
        return True

    if s.startswith(("if ", "elif ", "for ", "async for ",
                     "while ", "with ", "async with ")):
        return s.endswith(":")

    if s in ("else:", "try:", "finally:"):
        return True

    if s.startswith("except"):
        return s.endswith(":")

    return False

def update_delimiters(s):
    global paren_depth, bracket_depth, brace_depth

    # Ignore comments.
    if s.startswith("#"):
        return

    # Approximate delimiter accounting.
    # This is intentionally simple because the original source
    # has valid multiline expressions and we only need to know
    # whether a new line is inside them.
    paren_depth += s.count("(") - s.count(")")
    bracket_depth += s.count("[") - s.count("]")
    brace_depth += s.count("{") - s.count("}")

    paren_depth = max(paren_depth, 0)
    bracket_depth = max(bracket_depth, 0)
    brace_depth = max(brace_depth, 0)

for raw in lines:
    s = raw.strip()

    if not s:
        out.append("")
        continue

    if s == "============================================================":
        out.append("# " + s)
        continue

    if s == "---------------------------------------------------------------------------":
        out.append("# " + s)
        continue

    if s in SECTION_HEADINGS:
        out.append("# " + s)
        continue

    if s.startswith("#!"):
        out.append(s)
        continue

    if s == "from future import annotations":
        s = "from __future__ import annotations"

    # Top-level imports always reset indentation.
    if s.startswith(TOP_LEVEL):
        indent = 0
        out.append(s)
        update_delimiters(s)
        continue

    # Function/class declarations are top-level declarations.
    if s.startswith(("def ", "async def ", "class ")):
        indent = 0
        out.append(s)
        update_delimiters(s)

        if s.endswith(":") and current_depth() == 0:
            indent = 1

        continue

    # A section separator/comment does not affect indentation.
    if s.startswith("#"):
        out.append(s)
        continue

    # Dedent before elif/else/except/finally.
    if s.startswith(DEDENT_BEFORE):
        indent = max(indent - 1, 0)

    # A closing delimiter at the start of a line usually closes
    # a multiline expression.
    if s.startswith((")", "]", "}")):
        indent = max(indent - 1, 0)

    out.append("    " * indent + s)

    # Determine whether this line opens a Python block.
    opens_block = (
        is_block_opener(s)
        and current_depth() == 0
    )

    update_delimiters(s)

    if opens_block:
        indent += 1

    # Return/break/continue/pass do not open blocks.
    # No action needed.

dst.write_text(
    "\n".join(out) + "\n",
    encoding="utf-8",
)

print(f"Wrote {dst}")
