"""
Patch 008 -- surface remembered facts in "who are you" answers.

Patch 007 added the write path (remember that X -> ideas.jsonl
tagged remembered_fact). This patch makes that growth visible in
_answer_who_is_digital_todd()'s RECORDED section, alongside the
existing self-created-skills count, so identity growth shows up
in the answer Todd actually sees when he asks who Digital Todd
is -- not just in a one-off confirmation message at write time.

Run from repo root:
    python3 patch_008_surface_remembered_facts.py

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

old = '''        skills = profile.self_created_skills()
        if skills:
            recent = ", ".join(
                s.get("name", "unnamed") for s in skills[-5:]
            )
            recorded_parts.append(
                f"I have gained {len(skills)} logged "
                f"capabilities over time. Most recent: {recent}."
            )

        correction_stats = self.correction_engine.statistics()'''

new = '''        skills = profile.self_created_skills()
        if skills:
            recent = ", ".join(
                s.get("name", "unnamed") for s in skills[-5:]
            )
            recorded_parts.append(
                f"I have gained {len(skills)} logged "
                f"capabilities over time. Most recent: {recent}."
            )

        remembered = [
            i for i in profile.recent_ideas(limit=10000)
            if i.get("tag") == "remembered_fact"
        ]
        if remembered:
            recorded_parts.append(
                f"Todd has directly taught me {len(remembered)} "
                "things I've kept on record, most recently: "
                f"\\"{remembered[-1].get('content', '')[:100]}\\"."
            )

        correction_stats = self.correction_engine.statistics()'''

if "Todd has directly taught me" in content:
    print("SKIP: remembered-facts already surfaced in identity answer.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: remembered facts now surface in _answer_who_is_digital_todd().")
else:
    print("ERROR: anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)
