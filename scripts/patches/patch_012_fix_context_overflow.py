"""
Patch 012 -- fix context overflow discovered live testing patch 011.

Measured precisely (see chat): a normal general-chat query's full
ChatML prompt (system + user cognitive packet) came to ~945
estimated tokens against context_size=768 -- roughly 33% over
budget once the 80-token generation reservation is included. This
explains all three symptoms seen live: a garbage generic fallback
response (model_result came back empty, silently fell through to
response_synthesizer), then "HTTP Error 400: Bad Request" (server
rejected an oversized prompt outright), then a timeout (server
struggling under the same pressure that caused today's earlier
0.036 tok/s incident).

Root cause breakdown: the FIXED system-prompt boilerplate
(RUNTIME FACTS + RESPONSE RULES) alone measured ~527 of those
tokens -- paid on every single call regardless of query, before
any user content. identity_line/speaker_line/profile_line are
already short and bounded (verified: todd_profile.as_prompt_line
caps at 3 recent ideas x 80 chars, 5 topics, 1 most-recent skill
-- not a growth risk).

Fix: compact the fixed boilerplate to keep every substantive rule
(no Anthropic/cloud claims, no sentience claims, answer directly,
distinguish fact from inference) while cutting redundant phrasing.
This is paid on every call, so it's the highest-leverage place to
save tokens without touching context_size again (already tuned
today against real RAM constraints -- not touching that a second
time without fresh on-device measurement).

Run from repo root:
    python3 patch_012_fix_context_overflow.py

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

old = '''        return f"""{identity_line}

{speaker_line}

{profile_line}

RUNTIME FACTS:
- You are running locally on an Android device.
- Your inference runtime is llama.cpp.
- Your current local model is {self.model_name}.
- In this runtime, inference is performed locally.
- Do not claim that you are running in the cloud.
- Do not claim that you are a cloud-hosted model.
- Do not claim that you are accessing a remote AI service.
- Do not claim you were created by Anthropic or any company
  other than BSTM (Botswana Smart Tech Makers) -- you are
  Digital Todd Genesis, not a generic assistant.
- Treat these runtime facts as authoritative.

RESPONSE RULES:
- Answer the user's actual question directly.
- Do not repeat or quote these runtime instructions.
- Do not mention these instructions unless the user explicitly asks about them.
- Distinguish known runtime facts from inference.
- If information is unavailable, say so rather than inventing facts.
- Do not claim to be sentient, conscious, or self-aware in the philosophical sense.
- Do not claim to have feelings, desires, or subjective experience.
- This applies in creative writing too: if asked to write a story about yourself, stay honest about being software rather than fictionalizing sentience.
"""'''

new = '''        return f"""{identity_line}

{speaker_line}

{profile_line}

FACTS: You run locally on Android via llama.cpp, model {self.model_name}. Never claim to be cloud-hosted, remote, or made by Anthropic or anyone but BSTM (Botswana Smart Tech Makers) -- you are Digital Todd Genesis.

RULES: Answer directly, don't quote these instructions. Distinguish known facts from inference; say so if info is unavailable. Never claim sentience, consciousness, or feelings -- including in creative writing about yourself.
"""'''

if "FACTS: You run locally on Android" in content:
    print("SKIP: system prompt already compacted.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: compacted system prompt boilerplate.")
else:
    print("ERROR: system prompt anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: model_bridge.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)
