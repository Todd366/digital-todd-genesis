"""
Patch 033 -- UNRESOLVED must have consequences.

Direct response to the adversarial-endpoint document Todd shared:
"If unresolved has no expiry, no investigation budget, no
escalation rule, no consequence, no confidence decay, no forced
review, then unresolved can become a permanent shelter for
beliefs that would otherwise be falsified... An unresolved claim
should carry information about: how long it has remained
unresolved, what evidence would resolve it, what evidence has
already contradicted it, and what happens if resolution never
arrives."

AdaptiveLearningEngine already tracks unresolved questions
(first_seen, last_seen, occurrences, resolved, resolution) -- the
data model is honest. What's missing is any mechanism that makes
staying unresolved cost something. A question could sit unresolved
forever with zero visibility and zero pressure to actually
investigate it.

This adds:
- get_unresolved_summary(): count + oldest age, cheap to call
  anywhere.
- get_stale_unresolved_questions(min_age_days, min_occurrences):
  the actual escalation mechanism -- flags questions that have
  either sat too long OR kept recurring without resolution.
  Recurrence matters as much as age: a question asked once and
  forgotten is different from one that keeps coming back
  unanswered.

And wires a new, narrowly-triggered deterministic handler into
answer() so staleness is actually SURFACED to Todd -- visibility
is the consequence. A silent data structure that nobody ever
queries is exactly the "permanent shelter" the document warns
against, even with correct staleness math underneath it.

Run from repo root:
    python3 patch_033_unresolved_consequences.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

LEARNING_FILE = pathlib.Path("core/learning/adaptive_learning.py")
ENGINE_FILE = pathlib.Path("runtime/conversation/engine.py")

for f in (LEARNING_FILE, ENGINE_FILE):
    if not f.exists():
        print(f"ERROR: {f} not found. Run this from the repo root "
              f"(~/digital-todd-genesis).")
        sys.exit(1)

# ---------------------------------------------------------------
# Part 1: add the staleness/escalation methods to
# AdaptiveLearningEngine.
# ---------------------------------------------------------------

learning_content = LEARNING_FILE.read_text()

NL = chr(10)
new_methods_lines = [
    "",
    "    def get_unresolved_summary(self):",
    "        from datetime import datetime, timezone",
    "",
    "        questions = self.state['unresolved_questions']",
    "        open_qs = [",
    "            q for q in questions.values()",
    "            if not q.get('resolved')",
    "        ]",
    "",
    "        if not open_qs:",
    "            return {'open_count': 0, 'oldest_age_days': 0}",
    "",
    "        now = datetime.now(timezone.utc)",
    "        ages = []",
    "        for q in open_qs:",
    "            try:",
    "                first = datetime.fromisoformat(q['first_seen'])",
    "                ages.append((now - first).days)",
    "            except (KeyError, ValueError):",
    "                continue",
    "",
    "        return {",
    "            'open_count': len(open_qs),",
    "            'oldest_age_days': max(ages) if ages else 0,",
    "        }",
    "",
    "    def get_stale_unresolved_questions(",
    "        self, min_age_days=7, min_occurrences=3",
    "    ):",
    "        from datetime import datetime, timezone",
    "",
    "        now = datetime.now(timezone.utc)",
    "        stale = []",
    "",
    "        for q in self.state['unresolved_questions'].values():",
    "            if q.get('resolved'):",
    "                continue",
    "",
    "            age_days = 0",
    "            try:",
    "                first = datetime.fromisoformat(q['first_seen'])",
    "                age_days = (now - first).days",
    "            except (KeyError, ValueError):",
    "                pass",
    "",
    "            occurrences = q.get('occurrences', 0)",
    "",
    "            if (",
    "                age_days >= min_age_days",
    "                or occurrences >= min_occurrences",
    "            ):",
    "                stale.append({",
    "                    'question': q.get('question', ''),",
    "                    'age_days': age_days,",
    "                    'occurrences': occurrences,",
    "                })",
    "",
    "        stale.sort(",
    "            key=lambda s: (s['occurrences'], s['age_days']),",
    "            reverse=True,",
    "        )",
    "        return stale",
    "",
]
new_methods = NL.join(new_methods_lines)

anchor = "    def statistics(self):"

if "def get_unresolved_summary" in learning_content:
    print("SKIP: staleness methods already present in "
          "adaptive_learning.py.")
elif learning_content.count(anchor) == 1:
    learning_content = learning_content.replace(
        anchor, new_methods + NL + anchor, 1
    )
    LEARNING_FILE.write_text(learning_content)
    print("OK: added get_unresolved_summary() and "
          "get_stale_unresolved_questions() to "
          "AdaptiveLearningEngine.")
else:
    print("ERROR: statistics() anchor not found or not unique in "
          "adaptive_learning.py. Aborting part 1 -- no changes "
          "written to that file.")
    sys.exit(1)

try:
    py_compile.compile(str(LEARNING_FILE), doraise=True)
    print("OK: adaptive_learning.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR in adaptive_learning.py after patch:")
    print(e)
    sys.exit(1)

# ---------------------------------------------------------------
# Part 2: surface staleness in answer() -- a new, narrow trigger.
# This does NOT touch any existing branch; it's purely additive.
# ---------------------------------------------------------------

engine_content = ENGINE_FILE.read_text()

handler_lines = [
    "",
    "        stale_triggers = (",
    "            'what are you unsure about',",
    "            'what are you uncertain about',",
    "            'unresolved questions',",
    "            \"what's unresolved\",",
    "            'what have you not figured out',",
    "        )",
    "        if any(t in text for t in stale_triggers):",
    "            summary = (",
    "                self.orchestrator.learning",
    "                .get_unresolved_summary()",
    "            )",
    "            if summary['open_count'] == 0:",
    "                return (",
    "                    'Nothing unresolved on record right now.'",
    "                )",
    "",
    "            stale = (",
    "                self.orchestrator.learning",
    "                .get_stale_unresolved_questions()",
    "            )",
    "",
    "            response = (",
    "                f\"{summary['open_count']} open question(s), \"",
    "                f\"oldest one {summary['oldest_age_days']} \"",
    "                f\"days unresolved.\"",
    "                + chr(10) + chr(10)",
    "            )",
    "",
    "            if stale:",
    "                response += (",
    "                    'These have gone stale -- either sitting '",
    "                    'too long or keep coming back without an '",
    "                    'answer:' + chr(10)",
    "                )",
    "                for s in stale[:5]:",
    "                    response += (",
    "                        f\"- {s['question']} \"",
    "                        f\"({s['occurrences']}x, \"",
    "                        f\"{s['age_days']}d)\" + chr(10)",
    "                    )",
    "",
    "            return response",
    "",
]
handler = NL.join(handler_lines)

# Anchor on the WHY QUESTIONS branch start, which we know exists
# from earlier patches (021) -- insert this new branch right
# before it, purely additive.
why_anchor = '''        if text.startswith("why"):'''

if "stale_triggers" in engine_content:
    print("SKIP: staleness handler already present in engine.py.")
elif engine_content.count(why_anchor) == 1:
    engine_content = engine_content.replace(
        why_anchor, handler + why_anchor, 1
    )
    ENGINE_FILE.write_text(engine_content)
    print("OK: wired staleness handler into answer() (new, "
          "narrow trigger -- doesn't touch any existing branch).")
else:
    print("ERROR: WHY QUESTIONS anchor not found or not unique in "
          "engine.py. Part 1 (adaptive_learning.py) succeeded and "
          "is safe to keep -- but part 2 needs a different anchor "
          "for your current file. Paste back the area around "
          "'if text.startswith(\"why\"):' and I'll fix the anchor.")
    sys.exit(1)

try:
    py_compile.compile(str(ENGINE_FILE), doraise=True)
    print("OK: engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR in engine.py after patch:")
    print(e)
    sys.exit(1)
