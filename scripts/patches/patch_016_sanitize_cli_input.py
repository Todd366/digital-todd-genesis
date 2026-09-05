"""
Patch 016 -- strip control/escape sequences from raw CLI input.

Found live-testing the RAG pipeline: retrieved "evidence" included
a literal '\\x1b[A' (ANSI up-arrow escape sequence) embedded in a
stored message, meaning at some point Termux's terminal sent a raw
escape sequence into input() instead of it being intercepted for
line-editing/history navigation (readline support is inconsistent
on Termux). That polluted string then got persisted to episodic
memory and has been resurfacing as "evidence" in prompts ever
since.

This can't reliably fix Termux's terminal/readline behavior
itself, but it can stop polluted input from ever entering the
pipeline: strip C0 control characters and common ANSI escape
sequences from the raw input string right after capture, before
it's used for anything (routing, evidence storage, prompts).

Run from repo root:
    python3 patch_016_sanitize_cli_input.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

TARGET = pathlib.Path("interfaces/cli/digital_todd.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo root "
          f"(~/digital-todd-genesis).")
    sys.exit(1)

content = TARGET.read_text()

old = '''            message = input(
                "TODD: "
            ).strip()'''

new = '''            message = _sanitize_input(
                input(
                    "TODD: "
                ).strip()
            )'''

if "_sanitize_input(" in content and "def _sanitize_input" in content:
    print("SKIP: input sanitization already present.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)

    # Insert right after the first, single-line "import argparse"
    # -- avoids the multi-line "from ... import (X)" block
    # further down, which a naive line-scan would split apart.
    import_anchor = "import argparse" + chr(10)

    NL = chr(10)
    sanitizer_lines = [
        "import argparse",
        "import re",
        "",
        "_CONTROL_CHAR_RE = re.compile(",
        "    r'\\x1b\\[[0-9;]*[A-Za-z]"
        "|[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f\\x7f]'",
        ")",
        "",
        "",
        "def _sanitize_input(text):",
        "    return _CONTROL_CHAR_RE.sub('', text).strip()",
    ]
    sanitizer_block = NL.join(sanitizer_lines) + NL

    if content.count(import_anchor) != 1:
        print("ERROR: 'import argparse' anchor not found or not "
              "unique. Aborting -- no changes written.")
        sys.exit(1)

    content = content.replace(import_anchor, sanitizer_block, 1)

    TARGET.write_text(content)
    print("OK: added input sanitization (strips control chars / "
          "ANSI escape sequences from CLI input).")
else:
    print("ERROR: input() anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: digital_todd.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)
