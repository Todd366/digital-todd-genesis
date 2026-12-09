#!/usr/bin/env python3
"""
PATCH 058 - documentation only: roadmap 15.17 (active runtime proposal and audit of the existing autonomous code, B45), decision D20.
Run from repo root: python3 patch_058_active_runtime_audit.py
Idempotent; backups <file>.058.bak. Runs the isolated suite and prints the B1 check.
"""
import base64, os, py_compile, shutil, subprocess, sys

FILES = {}
EDITS = [('docs/ROADMAP_DIGITAL_TODD.md', "Not measured yet: reply quality with the compact prompt (the small model may follow short rules less well) - Todd's replay is the check; history window (still last three turns) and the chat reply length (80 tokens) are unchanged.\n", 'Not measured yet: reply quality with the compact prompt (the small model may follow short rules less well) - Todd\'s replay is the check; history window (still last three turns) and the chat reply length (80 tokens) are unchanged.\n\n### 15.17 Active runtime (PROPOSED) - audit of what already exists (read from the 2026-11-24 zip; NOT run on the device)\nOrigin: Todd pasted another AI\'s proposal of an "Autonomous Active Runtime" (continuous cycle observe / evaluate / plan / execute / verify / learn / reflect / continue; self-initiated and Todd-directed work; visible events; checkpoint and resume). Treated as a PROPOSAL, not a specification.\n| Existing piece | Size | What it does (VERIFIED by reading the code) | Last recorded output |\n|---|---|---|---|\n| `runtime/autonomous_cycle/cycle.py` (CLI `interfaces/cli/autonomous_cycle.py`) | 333 lines | **One-shot**: identity integrity check, `DataPortal` file scan (hashes), a scripted `SelfDialogue` (proposer, critic, evidence check, synthesis; template code, no model call), writes `data/learning_cycles/cycle_*.json`; prints, no loop, no scheduler | 1 cycle file, 2026-07-28 |\n| `runtime/research/research_loop.py` | 891 lines | **One-shot** `run()`: knowledge graph, hypothesis / contradiction / uncertainty / curiosity engines, prediction ledger and resolver, system health, meta controller, improvement engine, BSTM engine, trading brain | 26 research files, last 2026-08-29; one test (`test_semantic_workspace`) |\n| `runtime/self_dialogue/debate.py` | 212 lines | the scripted dialogue above | used by the two above |\n| `core/goals/goal_memory.py`, `core/planning/adaptive_planner.py` | 358 / 69 lines | goal store and a plan builder; used by the grounded orchestrator and the research loop; behaviour on the device UNKNOWN | - |\n| `runtime/dream/`, `runtime/reflection/` | empty packages | nothing | - |\n| data: `autonomous_runtime/cycles.jsonl`, `autonomous_evolution/evolution_log.jsonl` | 1 / 11 lines | small logs from earlier runs | - |\nFinding B45 (P1, VERIFIED by reading): the autonomous parts are one-shot scripts, last run in July and August, not connected to the conversation, not scheduled, and their "learning" is deterministic bookkeeping; no part of Digital Todd runs when Todd is silent.\n| Proposed component | Exists? |\n|---|---|\n| Active runtime manager (loop) | NO |\n| Cognitive scheduler | NO |\n| Autonomous work manager | PARTLY (goals, planner; use UNKNOWN) |\n| Event stream (observable events) | NO (prints only) |\n| Data-flow observer | PARTLY (`DataPortal` scan) |\n| Sandbox monitor | NO (no sandbox, M-14) |\n| Dialogue handler for questions to Todd | UNKNOWN (`data/questions` holds 1 file) |\n| Checkpoint manager | NO for cycles (identity state is persisted; cycle resume is not) |\n| Permission controller | NO (the gated-action list exists only in the roadmap) |\nDesign rules I attach to the proposal (Claude\'s, PROPOSED; challenged against this phone): the loop is mostly plain code (state checks, reading files, running tests); the model is used only when idle and yields the moment Todd types (one model slot, reading about 8 tokens a second); every result the small model produces on its own is stored as `self-generated, unverified`; Android may kill Termux, so a wake lock and checkpoint and resume are required and no 24/7 claim is made; self-initiated work starts read-only (BSTM audit), then its own knowledge, last its own code, and any change to its own code is a proposal written in the sandbox that Todd merges (the "change core rules" gate stays off); activity must have substance: nothing to do is a valid state.\nProposed order (after the quality suite and the sandbox): (1) append-only event log plus checkpoint and resume, (2) permission controller from the gated list, (3) scheduler that yields to conversation, (4) first task: a read-only BSTM repository audit using `DataPortal`, with tests, (5) questions queue shown to Todd at the next open, (6) sandbox work, (7) code proposals. Decision D20 below.\n', '### 15.17 Active runtime'), ('docs/ROADMAP_DIGITAL_TODD.md', "| Todd's resume brief and voice session of 2026-11-24 |", "| Todd's resume brief and voice session of 2026-11-24 |\n| D20 | 2026-12-05 | Active runtime (continuous self-initiated work) recorded as a PROPOSAL (15.17) after the quality suite and the sandbox; first step is a read-only audit; existing one-shot autonomous parts are extended, not rebuilt; self-code changes stay sandbox proposals | Todd's request 2026-12-05 |", '| D20 | 2026-12-05')]
PREREQ = ('docs/ROADMAP_DIGITAL_TODD.md', '### 15.16 B42 closed', 'patch 057 not applied (roadmap 15.16 missing)')
NUM = '058'

def fail(m):
    print("ABORT:", m); sys.exit(1)

def tracked_modified():
    r = subprocess.run("git status --short | grep -vc '^??'", shell=True, capture_output=True, text=True)
    h = subprocess.run("git diff -- data | sha1sum", shell=True, capture_output=True, text=True)
    return r.stdout.strip() + "|data:" + h.stdout.split()[0]

if not os.path.exists("run_digital_todd.py"): fail("run from the repo root")
if PREREQ[1] not in open(PREREQ[0], encoding="utf-8").read(): fail(PREREQ[2])

pending = []
for path, old, new, marker in EDITS:
    src = open(path, encoding="utf-8").read()
    if marker in src:
        print("SKIP (already applied):", marker[:50].replace("\n", " ")); continue
    if src.count(old) != 1:
        fail("anchor not found exactly once in %s: %r" % (path, old[:70]))
    pending.append((path, old, new))
print("DRY-RUN OK: %d edit(s) pending" % len(pending))

before = tracked_modified()
touched = {p for p, _, _ in pending} | {p for p in FILES if os.path.exists(p)}
for path in sorted(touched):
    if not os.path.exists(path + "." + NUM + ".bak"):
        shutil.copy2(path, path + "." + NUM + ".bak")
for path, old, new in pending:
    cur = open(path, encoding="utf-8").read()
    open(path, "w", encoding="utf-8").write(cur.replace(old, new, 1)); print("EDIT:", path)
for path, b64 in FILES.items():
    data = base64.b64decode(b64)
    if os.path.exists(path) and open(path, "rb").read() == data:
        print("SKIP (identical):", path); continue
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "wb").write(data); print("WRITE:", path)

for path in sorted({p for p, _, _, _ in EDITS if p.endswith(".py")} | {p for p in FILES if p.endswith(".py")}):
    try: py_compile.compile(path, doraise=True)
    except Exception as exc:
        fail("compile error in %s: %s (restore: cp %s.%s.bak %s)" % (path, exc, path, NUM, path))

rc = subprocess.run([sys.executable, "tools/run_tests.py"]).returncode
after = tracked_modified()
print("B1 CHECK %s (tracked data diff: %s -> %s)" % ("PASS" if before.split("|")[1] == after.split("|")[1] else "FAIL", before, after))
if rc != 0:
    fail("tests failed (restore backups: *.%s.bak)" % NUM)
print("PATCH %s OK" % NUM)
