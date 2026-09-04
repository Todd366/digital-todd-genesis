"""
Patch 002 — ChatML formatting + stop tokens for model_bridge.

Bug (confirmed live, "hi am todd" test): the model call hits
llama.cpp's raw /completion endpoint with a hand-built plain-text
prompt (system prompt + "\n\n" + user message), no chat template,
no stop sequences. Qwen2.5-1.5B-Instruct-GGUF was fine-tuned on
ChatML format (<|im_start|>role ... <|im_end|>). Fed raw text, a
small instruct model has nothing telling it where to stop, so it
drifts into generic instruction-completion scaffolding instead of
answering and stopping -- exactly what you saw:

    "Consider the likelihood of each piece of evidence being
    correct... Answer: Hi, am Todd..."

Fix:
1. Wrap system + user in proper ChatML with an open assistant turn.
2. Add stop sequences so generation halts at the model's own
   turn boundary instead of running on.

This does not touch _enforce_identity_boundary (unrelated, keeps
working as a safety net) or _runtime_system_prompt's content --
only how it's packaged and sent to /completion.

Run from repo root:
    python3 patch_002_chatml_stop_tokens.py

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

# ---------------------------------------------------------------
# 1. Add a ChatML prompt-builder method, anchored right before
#    generate().
# ---------------------------------------------------------------

generate_anchor = "    def generate(self, prompt):"

chatml_method = '''    def _build_chatml_prompt(self, user_message: str) -> str:
        system_text = self._runtime_system_prompt().strip()
        return (
            f"<|im_start|>system\\n{system_text}<|im_end|>\\n"
            f"<|im_start|>user\\n{user_message}<|im_end|>\\n"
            f"<|im_start|>assistant\\n"
        )

    def generate(self, prompt):'''

if "_build_chatml_prompt" in content:
    print("SKIP: _build_chatml_prompt already present.")
else:
    if content.count(generate_anchor) != 1:
        print("ERROR: generate() anchor not found or not unique. Aborting.")
        sys.exit(1)
    content = content.replace(generate_anchor, chatml_method, 1)
    print("OK: inserted _build_chatml_prompt().")

# ---------------------------------------------------------------
# 2. Replace the raw full_prompt + payload construction with the
#    ChatML version + stop tokens.
# ---------------------------------------------------------------

payload_old = '''            full_prompt = (
                self._runtime_system_prompt()
                + "\\n\\n"
                + prompt
            )

            payload = json.dumps({
                "prompt": full_prompt,
                "n_predict": self.max_tokens,
            }).encode("utf-8")'''

payload_new = '''            full_prompt = self._build_chatml_prompt(prompt)

            payload = json.dumps({
                "prompt": full_prompt,
                "n_predict": self.max_tokens,
                "stop": [
                    "<|im_end|>",
                    "<|im_start|>",
                ],
            }).encode("utf-8")'''

if '"stop": [' in content and '_build_chatml_prompt(prompt)' in content:
    print("SKIP: payload already using ChatML + stop tokens.")
else:
    if content.count(payload_old) != 1:
        print("ERROR: payload anchor not found or not unique. "
              "File may already differ from expected baseline. Aborting.")
        sys.exit(1)
    content = content.replace(payload_old, payload_new, 1)
    print("OK: patched generate() to use ChatML prompt + stop tokens.")

TARGET.write_text(content)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: model_bridge.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

print()
print("DONE. Verify with:")
print('  python3 -m interfaces.cli.digital_todd --user Todd')
print('  (type: hi am todd)')
print('  -> should NOT show "Consider the likelihood..." leak text,')
print('     should stop cleanly instead of running on.')
