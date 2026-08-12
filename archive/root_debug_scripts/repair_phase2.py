from pathlib import Path

src = Path("phase_2_runtime_truth_audit.py.broken")
dst = Path("phase_2_runtime_truth_audit.py.reconstructed")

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

# The damaged source has top-level declarations intact.
# Everything between two top-level declarations belongs to
# the preceding declaration unless it is explicitly top-level.

out = []

# Current indentation level inside a function/class.
indent = 0

# Stack of active block types.
stack = []

# Track multiline (), [], {} expressions.
paren = 0
bracket = 0
brace = 0

def nesting():
    return paren + bracket + brace

def update_delimiters(s):
    global paren, bracket, brace

    # Crude but safe enough for this source because strings are
    # predominantly ordinary literals.
    paren += s.count("(") - s.count(")")
    bracket += s.count("[") - s.count("]")
    brace += s.count("{") - s.count("}")

    paren = max(0, paren)
    bracket = max(0, bracket)
    brace = max(0, brace)

def is_top_level_declaration(s):
    return s.startswith((
        "def ",
        "async def ",
        "class ",
    ))

def is_clause(s):
    return s.startswith((
        "elif ",
        "else:",
        "except ",
        "except:",
        "finally:",
    ))

def is_block_start(s):
    if nesting() != 0:
        return False

    if s.endswith(":"):
        return True

    return False

def clause_type(s):
    if s.startswith(("elif ", "else:")):
        return "if"

    if s.startswith("except"):
        return "try"

    if s == "finally:":
        return "try"

    return None

for raw in lines:
    s = raw.strip()

    if not s:
        out.append("")
        continue

    # Fix known malformed import if encountered.
    if s == "from future import annotations":
        s = "from __future__ import annotations"

    # Section labels are comments.
    if s in SECTION_HEADINGS:
        out.append("# " + s)
        indent = 0
        stack.clear()
        paren = bracket = brace = 0
        continue

    # Separators.
    if s in {
        "============================================================",
        "---------------------------------------------------------------------------",
    }:
        out.append("# " + s)
        continue

    # Shebang.
    if s.startswith("#!"):
        out.append(s)
        continue

    # Top-level imports.
    if s.startswith(("from ", "import ")):
        indent = 0
        stack.clear()
        paren = bracket = brace = 0
        out.append(s)
        continue

    # New top-level function/class.
    if is_top_level_declaration(s):
        indent = 0
        stack.clear()
        paren = bracket = brace = 0

        out.append(s)

        if s.endswith(":"):
            indent = 1
            stack.append(
                "class" if s.startswith("class ") else "function"
            )

        continue

    # If this is an explicit clause, align it with the matching
    # parent block before writing it.
    if is_clause(s):
        if stack:
            if s.startswith(("elif ", "else:")):
                while stack and stack[-1] != "if":
                    stack.pop()
                if stack and stack[-1] == "if":
                    stack.pop()

            elif s.startswith("except") or s == "finally:":
                while stack and stack[-1] != "try":
                    stack.pop()
                if stack and stack[-1] == "try":
                    stack.pop()

        indent = max(1, len(stack))

        out.append("    " * indent + s)

        if s.startswith(("elif ", "else:")):
            stack.append("if")
        else:
            stack.append("try")

        continue

    # Closing delimiters should be written at the current expression
    # level, then reduce expression nesting.
    if s.startswith((")", "]", "}")):
        out.append("    " * indent + s)
        update_delimiters(s)
        continue

    # Normal source line.
    out.append("    " * indent + s)

    # Update expression nesting before deciding whether a colon opens
    # a Python block.
    before = nesting()
    update_delimiters(s)
    after = nesting()

    # Only a colon outside multiline expressions opens a control block.
    if (
        s.endswith(":")
        and before == 0
        and after == 0
    ):
        if s.startswith("if "):
            stack.append("if")
        elif s.startswith("for ") or s.startswith("async for "):
            stack.append("for")
        elif s.startswith("while "):
            stack.append("while")
        elif s.startswith("try:"):
            stack.append("try")
        elif s.startswith(("with ", "async with ")):
            stack.append("with")
        elif s.startswith("class "):
            stack.append("class")
        elif s.startswith(("def ", "async def ")):
            stack.append("function")
        elif s.startswith("except"):
            stack.append("try")
        elif s.startswith("finally:"):
            stack.append("try")
        else:
            # Dictionary/class/function literals with a colon are
            # not reliably distinguishable here, so don't create
            # a new structural block for generic colons.
            pass
        else:
            pass

        # Only increase indentation for known control structures.
        if stack and stack[-1] in {
            "if",
            "for",
            "while",
            "try",
            "with",
            "class",
            "function",
        }:
            indent += 1

dst.write_text(
    "\n".join(out) + "\n",
    encoding="utf-8",
)

print("Wrote:", dst)
