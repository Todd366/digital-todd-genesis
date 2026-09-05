"""
Patch 018 -- log raw model output when it falls through to the
generic synthesizer fallback.

Live-tested the exact same message twice: a standalone debug
script got a clean, sensible generation from the model ("Hello,
buddy. I'm not sure what you're asking about..."), but the live
CLI, calling the identical code path, fell through to the generic
response_synthesizer fallback ("I recognise this as a goal or
creation intention...") for the same message. generate() is
called unconditionally either way (confirmed by reading
cognitive_response() directly) -- so this isn't a routing bug,
it's model_result coming back empty on some calls and not others.

Most likely cause: temperature=0.8 sampling variance on a small
1.5B model occasionally produces output that _clean_model_output()
strips down to empty (or the model produces something genuinely
empty/degenerate). Rather than guess further and risk another
blind patch, this adds durable logging: whenever model_result is
empty and the fallback fires, the raw pre-clean text and the full
prompt get appended to logs/empty_generation_debug.jsonl. Next
time this happens, there's ground truth to look at instead of
needing to reproduce it live with a throwaway debug script.

This changes no behavior -- same fallback logic, same response to
the user. It only adds a paper trail for what's currently a
silent, hard-to-reproduce failure mode.

Run from repo root:
    python3 patch_018_log_empty_generation.py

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

old = '''        response = model_result

        if not response:

            response = (
                self.response_synthesizer
                .synthesize(trace)
            )'''

NL = chr(10)
new_lines = [
    "        response = model_result",
    "",
    "        if not response:",
    "",
    "            self._log_empty_generation(",
    "                message, model_prompt, model_response_text",
    "            )",
    "",
    "            response = (",
    "                self.response_synthesizer",
    "                .synthesize(trace)",
    "            )",
]
new = NL.join(new_lines)

if "_log_empty_generation" in content:
    print("SKIP: empty-generation logging already present.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)

    # Add the logging method right after remember_conversation,
    # same anchor patch 001 used for the speaker helpers -- keeps
    # all small utility methods grouped together near __init__.
    helper_anchor = "    def _speaker_is_todd(self) -> bool:"

    helper_lines = [
        "    def _log_empty_generation(",
        "        self, message, prompt, raw_text",
        "    ):",
        "        import json",
        "        from pathlib import Path",
        "        from datetime import datetime, timezone",
        "",
        "        log_path = Path('logs/empty_generation_debug.jsonl')",
        "        log_path.parent.mkdir(parents=True, exist_ok=True)",
        "",
        "        entry = {",
        "            'timestamp': datetime.now(",
        "                timezone.utc",
        "            ).isoformat(),",
        "            'message': message,",
        "            'raw_model_output': raw_text,",
        "            'prompt_char_length': len(prompt),",
        "        }",
        "",
        "        try:",
        "            with open(log_path, 'a') as f:",
        "                f.write(json.dumps(entry) + chr(10))",
        "        except Exception:",
        "            pass",
        "",
        "    def _speaker_is_todd(self) -> bool:",
    ]
    helper = NL.join(helper_lines)

    if content.count(helper_anchor) != 1:
        print("ERROR: helper anchor not found or not unique. "
              "Aborting -- no changes written.")
        sys.exit(1)

    content = content.replace(helper_anchor, helper, 1)

    TARGET.write_text(content)
    print("OK: added empty-generation logging to "
          "logs/empty_generation_debug.jsonl.")
else:
    print("ERROR: fallback anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)
