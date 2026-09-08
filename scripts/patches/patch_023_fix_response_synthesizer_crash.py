"""
Patch 023 -- fix a real crash: AttributeError: 'str' object has
no attribute 'get'.

Live-tested, hard crash: typing "why" alone (bare, no punctuation)
killed the whole CLI session with a traceback ending in
core/conversation/response_synthesizer.py, synthesize():

    model_response = model_result.get("response")
    AttributeError: 'str' object has no attribute 'get'

Root cause: model_result = model_bridge.get("result", {}) assumes
trace["model_bridge"]["result"] is a dict with a "response" key.
It never is -- per runtime/conversation/engine.py, that value is
always set directly to the cleaned response STRING (the output of
_clean_model_output()). So model_result.get("response") was
guaranteed to crash any time synthesize() reached that branch with
a non-empty model_bridge dict in trace, which is every call --
engine.py always populates trace["model_bridge"].

This is a pre-existing bug, not something patches 019-022
introduced. Those patches removed shortcuts that used to route
around cognitive_response()'s fallback chain for messages like
bare "why", which is why this dormant crash started firing.

Fix: use the string directly, no .get(). Everything else in
synthesize() is unaffected.

Run from repo root:
    python3 patch_023_fix_response_synthesizer_crash.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

TARGET = pathlib.Path("core/conversation/response_synthesizer.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo root "
          f"(~/digital-todd-genesis).")
    sys.exit(1)

content = TARGET.read_text()

old = '''        model_bridge = trace.get(
            "model_bridge",
            {}
        )

        model_result = model_bridge.get(
            "result",
            {}
        )

        model_response = model_result.get(
            "response"
        )'''

new = '''        model_bridge = trace.get(
            "model_bridge",
            {}
        )

        model_response = model_bridge.get(
            "result",
            ""
        )

        if not isinstance(model_response, str):
            model_response = ""'''

if "if not isinstance(model_response, str):" in content:
    print("SKIP: crash already fixed.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: fixed response_synthesizer.py crash "
          "(model_result was always a string, never a dict).")
else:
    print("ERROR: anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: response_synthesizer.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

print()
print("Verify with:")
print('  python3 -m interfaces.cli.digital_todd --user Todd')
print('  (type: why)')
print('  -> should respond normally, no traceback/crash')
