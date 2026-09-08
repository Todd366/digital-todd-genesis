"""
Patch 022 -- detect and reject verbatim echo.

Live-tested: the model sometimes generates the user's own message
back as its "response" -- e.g. user typed "ok fair what else do
you understand" and the entire visible reply was the identical
text "ok fair what else do you understand". Todd called this out
directly: "no Digital Todd should answer that not copy it."

_clean_model_output() only strips leaked CLI/terminal markers
(build info, prompt echoes from the old subprocess-parsing era)
-- it has no check for the model copying the actual input back.
This adds one: if the cleaned model output matches the user's
message (case/whitespace-insensitive, catches near-exact matches
too), treat it as a failed generation -- same as an empty result
-- so it falls through to the existing synthesizer/intelligence
fallback chain instead of showing an echo.

Run from repo root:
    python3 patch_022_reject_echo.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

TARGET = pathlib.Path("runtime/conversation/engine.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo root "
          f"(~/digital-todd-genesis).")
    sys.exit(1)

content = TARGET.read_text()

old = '''        model_result = (
            self._clean_model_output(
                model_response_text
            )
        )'''

NL = chr(10)
new_lines = [
    "        model_result = (",
    "            self._clean_model_output(",
    "                model_response_text",
    "            )",
    "        )",
    "",
    "        if self._is_echo(model_result, message):",
    "            model_result = \"\"",
]
new = NL.join(new_lines)

if "_is_echo" in content:
    print("SKIP: echo detection already present.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    print("OK: added echo detection after model_result cleaning.")
else:
    print("ERROR: model_result anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

# Add the _is_echo helper method near the other small utility
# methods (same anchor patch 001 used).
helper_anchor = "    def _speaker_is_todd(self) -> bool:"

helper_lines = [
    "    def _is_echo(self, response, message):",
    "        if not response or not message:",
    "            return False",
    "",
    "        def normalize(t):",
    "            return \" \".join(t.lower().split())",
    "",
    "        r = normalize(response)",
    "        m = normalize(message)",
    "",
    "        if r == m:",
    "            return True",
    "",
    "        # near-exact: response is just the message plus a",
    "        # few extra characters (punctuation, a trailing word)",
    "        if m and (r.startswith(m) or r.endswith(m)):",
    "            extra = len(r) - len(m)",
    "            if extra <= 5:",
    "                return True",
    "",
    "        return False",
    "",
    "    def _speaker_is_todd(self) -> bool:",
]
helper = NL.join(helper_lines)

if content.count(helper_anchor) != 1 and "def _is_echo" not in content:
    print("ERROR: helper anchor not found or not unique. "
          "Aborting -- no changes written.")
    sys.exit(1)
elif "def _is_echo" not in content:
    content = content.replace(helper_anchor, helper, 1)
    print("OK: added _is_echo() helper method.")

TARGET.write_text(content)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)
