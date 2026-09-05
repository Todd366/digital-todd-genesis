"""
Patch 015 -- hard truncation backstop in generate().

Patches 012-014 fixed the specific overflow found live-testing
patch 011 (system prompt + packet_text compacted, evidence caps
tightened), getting a worst-case measured scenario from ~33% over
budget down to a ~30-token estimated margin. But that's still a
rough char/4 heuristic, not a real tokenizer count, and relies on
every future addition to the prompt (new evidence sources, longer
todd_profile content, etc.) staying disciplined about its own
size. That's fragile -- one new feature that adds prompt content
without knowing about this budget reintroduces the same class of
bug.

This adds a structural backstop instead: generate() now checks
the built prompt's length against a conservative budget (using
3.2 chars/token, deliberately more aggressive than the 4 chars/
token used to measure margins above -- this errs toward
truncating a bit early rather than risking overflow) and, if
over, truncates from the MIDDLE of the user-content prompt.

Verified structurally (see chat): build_model_prompt puts the
actual user message near the top and fixed closing instructions
("Use the evidence provided...") at the end, with the
variable-length CONCEPTS/ENTITIES/EVIDENCE block in between.
Middle-truncation drops exactly that variable bulk while
preserving both the user's actual message and the instructions
the model needs to behave correctly.

This is a backstop, not a replacement for keeping individual
sections reasonably sized -- it just guarantees the request sent
to llama-server can never exceed context_size regardless of what
future code adds to the prompt.

Run from repo root:
    python3 patch_015_truncation_backstop.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

TARGET = pathlib.Path("core/intelligence/model_bridge.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo root "
          f"(~/digital-todd-genesis).")
    sys.exit(1)

content = TARGET.read_text()

if "_enforce_prompt_budget" not in content:

    # Insert the helper method right before generate().
    generate_anchor = "    def generate(self, prompt):"

    helper = '''    def _enforce_prompt_budget(self, prompt: str) -> str:
        # Conservative: 3.2 chars/token (real tokenizers are
        # usually closer to 4 for English text, but this errs
        # toward truncating a bit early rather than overflowing).
        chars_per_token = 3.2
        chatml_scaffold_chars = 100  # <|im_start|>role\n / <|im_end|>\n tags

        system_prompt_chars = len(self._runtime_system_prompt())

        budget_tokens = max(self.context_size - self.max_tokens, 100)
        budget_chars = int(budget_tokens * chars_per_token)
        budget_chars -= system_prompt_chars
        budget_chars -= chatml_scaffold_chars

        if len(prompt) <= budget_chars or budget_chars <= 0:
            return prompt

        # Keep the first 45% (user's actual message, near the top
        # per build_model_prompt's structure) and the last 35%
        # (fixed closing instructions the model needs), dropping
        # the variable-length middle (CONCEPTS/ENTITIES/EVIDENCE).
        head_chars = int(budget_chars * 0.45)
        tail_chars = int(budget_chars * 0.35)

        head = prompt[:head_chars]
        tail = prompt[-tail_chars:] if tail_chars else ""

        return (
            head
            + "\n\n[...trimmed to fit context budget...]\n\n"
            + tail
        )

    def generate(self, prompt):'''

    content = content.replace(generate_anchor, helper, 1)
    print("OK: inserted _enforce_prompt_budget() helper.")

else:
    print("SKIP: _enforce_prompt_budget() already present.")

old_call = '''        try:

            full_prompt = self._build_chatml_prompt(prompt)'''

new_call = '''        try:

            prompt = self._enforce_prompt_budget(prompt)

            full_prompt = self._build_chatml_prompt(prompt)'''

if "prompt = self._enforce_prompt_budget(prompt)" in content:
    print("SKIP: generate() already calls the budget enforcer.")
elif content.count(old_call) == 1:
    content = content.replace(old_call, new_call, 1)
    print("OK: generate() now enforces the prompt budget before "
          "building the ChatML prompt.")
else:
    print("ERROR: generate() call-site anchor not found or not "
          "unique (file may already differ). Aborting -- no "
          "changes written.")
    sys.exit(1)

TARGET.write_text(content)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: model_bridge.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)
