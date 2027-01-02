# DIGITAL TODD GENESIS — ROADMAP & BUILDER PROTOCOL

Audience: any engineer or AI building Digital Todd. Owner and sole decision-maker: Todd (Thobo Atlang Mosanako, founder of BSTM).
Written: 2026-10-26 (audit session). Last updated: 2026-11-07 (patches 046-047). Update the STATUS tables in place; append to the DECISION LOG; never rewrite history.

Evidence labels used here: **VERIFIED** (observed on Todd's phone or in a reproducible check) · **SANDBOX** (reproduced in the builder's sandbox from Todd's zip, not on the phone) · **INFERRED** · **PROPOSED** · **UNKNOWN** · **BLOCKED**.

---

## 0. HOW TO USE THIS DOCUMENT (read first)

### 0.1 Communication protocol (Todd's rule)
- Todd does not want chat explanations; they waste tokens. **All explanation lives in this file.**
- The builder talks to Todd with **paste-ready code blocks** (Termux) and **patch files**. Block comments may carry one-line labels. Nothing else.
- If something fails, the block must print the evidence needed (never ask Todd to describe it). Blockers go in section 8, not in chat.
- Todd's replies are raw Termux output. Parse it; do not ask him to restate it.

### 0.2 Non-negotiable rules (from Todd's own documents)
1. **Precision sequence:** Todd's words → search relevant sources → recover the established meaning → compare with current context → respond to the actual request. Never answer from filler.
2. **UNKNOWN stays UNKNOWN.** Claim ≠ evidence. Simulation ≠ history. Architecture ≠ implementation ≠ operational success.
3. **Never fake access or execution.** Distinguish CAN / MAY / DID access, DID EXECUTE, DID CHANGE, VERIFIED.
4. **No self-selected direction.** Candidate ≠ Direction; relevance ≠ authorization. "Resume" = re-inspect current state, then continue the existing track.
5. **Golden rule:** learn the current system before touching it. Inspect → understand → build → verify → report.
6. **Production-ready by default;** smallest implementation that is genuinely robust. No demos presented as systems.
7. **Ecosystem-aware, project-local:** reuse before rebuilding; do not modify other Todd projects (BSTM-X platform, FlowLedger, etc.) without authorization.
8. **Approval required (stop and put in section 8):** deleting tracked files or archives, untracking data, hosted-LLM spend, changing authentication, destructive migrations, cross-project changes, anything financial.
9. **No-Deletions Rule** (repo baseline `docs/architecture/clean_core/CLEAN_CORE_BASELINE.md`): classification precedes deletion; nothing is deleted or archived on reachability alone. **Git history ≠ backup** (`backups/` is git-ignored).
10. **The Constitution binds the builder:** `docs/constitution/digital_todd_constitution_v0.1.md` (13 articles) and the memory ontology `docs/schemas/memory_ontology_v0.1.md` (20 record types). Section 4.0 maps each article to work packages.

### 0.3 Patch discipline (how every change ships)
- Deliver as `patch_NNN_<name>.py`, run from the repo root. Required properties: refuses to run outside the repo; every edit is an exact anchor that must occur **exactly once**; dry-run all anchors before editing anything; `.NNN.bak` backups; idempotent (re-run = SKIP); `py_compile` of touched files; full test suite at the end; non-zero exit and restore hint on failure.
- Every behavior change ships with tests. Test runner is `unittest` (pytest is not installed on the phone). Stub `yfinance` in tests that import the engine. Tests that construct the engine must not replace `model_bridge` wholesale (a `MagicMock` bridge makes `speaker.is_todd` truthy — see Decision D9); patch `model_bridge.generate` instead.
- Number patches sequentially. Next free number: **053**. Patches 037–043 live at the repo root and should move to `scripts/patches/` (task P0-6).
- Resume command (read-only): `bash tools/resume_check.sh` (`--tests` adds the isolated suite). **Run tests only with `python3 tools/run_tests.py`; a bare `unittest discover` modifies live data (B1).**

### 0.4 Entry points (VERIFIED)
| Entry | Purpose | Speaker gate |
|---|---|---|
| `python3 -m interfaces.cli.digital_todd` | conversation core (the real product) | passphrase (patch 037) |
| `python3 -m interfaces.web.server` | local web UI, 127.0.0.1 | passphrase at server start only |
| `python3 run_digital_todd.py` | cognitive trace loop (older, produces boilerplate "I have processed your input…") | none |
| `interfaces/cli/research_mode.py` | autonomous research loop | never run by Todd (UNKNOWN behavior) |

---

## 1. ENVIRONMENT FACTS (VERIFIED on Todd's phone, Oct 2026)

| Fact | Value | Source |
|---|---|---|
| Device RAM | 3712 MB total; ~880–1300 MB available with model loaded | `free -m` |
| Internal storage (Termux home) | ~8 GB free | `dt_sd.sh status` |
| SD card `/storage/0000-0000` | 61.8 GB total. Free space **fluctuates**: 1.9 GB (2026-10-13), 2.4 GB (10-31), **38,201,152 KB ≈ 36.4 GiB (2026-11-06 snapshot)** | `df -Pk` |
| Todd's belief about SD space | "58 GB free" — **CONTRADICTED** by every `df` so far (best case 36.4 GiB free on 11-06; 58 GB matched *used* space on 10-13) | conflict C1 |
| Memory at 2026-11-06 snapshot | `free -m`: total 3712, **used 2815**, free 125, buff/cache 771, **available 585 MB with llama-server NOT running** (`pgrep` empty). During the session `mem_avail_mb` was 402 / 398 / 360 | `dt_state.txt`, `model_bridge.log` |
| Internal storage 2026-11-06 | 6,355,384 KB free (≈ 6.1 GiB) | `dt_state.txt` |
| SD writability | writable via `~/storage/external-1` (backup of 65 MB succeeded); cannot hold symlinks/modes | `dt_sd.sh backup` |
| Model | Qwen2.5-1.5B-Instruct Q4_K_M, 1.1 GB, in `~/.cache/huggingface/hub/…/snapshots/*/` | `ls -lL` |
| Server | `llama-server -c 768 -t 6 -np 1 --port 8090`; ctx 768 (older notes say 1536 — conflict C2) | `pgrep -a` |
| Speed | prompt eval ≈ 8–9 tok/s, generation ≈ 4–7 tok/s; short prompt 2.5 s; real prompt (~470 tokens) 56–136 s per call | `llama_server.log`, `model_bridge.log` |
| Tests | 144 passing at patch 045 (28.8 s isolated on the phone); 159 after 047 (SANDBOX 9.6 s), `unittest` | patch 045 run / SANDBOX |
| Python | Termux system Python; no pytest; no network in the builder sandbox | — |

---

## 2. CURRENT STATE MAP

### 2.1 What exists and is VERIFIED on the phone
| Capability | Where | Verified by |
|---|---|---|
| Passphrase speaker verification (scrypt/PBKDF2, lockout, hash outside repo `~/.digital_todd/`) | `core/identity/speaker_auth.py` | wrong passphrase rejected, right one verified |
| Hash-chained identity journal (`data/identity/journal.jsonl`, git-ignored); `decision:` / `lesson:` / `milestone:` commands; journal line in Todd-only prompt | `core/identity/identity_journal.py` | entry #3 logged; 10 sessions counted |
| "Who am I to you" deterministic answer (Todd vs guest) | `engine._answer_who_am_i` | live reply |
| Evidence-first answering: key-term search over library + profile ideas + journal + session; honest UNKNOWN reply; extractive fallback; groundedness check; `Sources:` line; `model:` escape hatch | `core/precision/evidence_first.py`, `engine.cognitive_response` | "show me wonders" |
| Phrase recovery from Todd's own documents | same + `data/library/processed/todd_precision_continuity_v2.md` | "show me wonders" returned Todd's definition |
| Model bridge observability (`logs/llama_server.log`, `logs/model_bridge.log`); model failure never shown as an answer | `core/intelligence/model_bridge.py` | log lines |
| Prompt-cache-stable system prompt layout (static first, cycle number last) | model_bridge | **cache reuse VERIFIED** 2026-10-31 (439 of 454 prompt tokens reused: 55 s → 2.7–6.5 s) |
| Library auto-ingest (`data/library/incoming/*.md` → processed + index) | `core/knowledge_library` | file moved to `processed/` |
| BSTM-X analysis engine in SIGNAL_ONLY mode (no execution) | `engines/bstm_x/` | per memory; not re-run this session (UNVERIFIED today) |
| Backup to SD (git bundle + data tarball) | `dt_sd.sh backup` | 51 MB + 14 MB written |

### 2.2 Code reachability (SANDBOX, `python3 tools/audit_graph.py .`)
309 Python files outside `archive/`:
- **96 reachable** from the three entry points.
- **106 reachable only from tests** (70 non-init modules, ~9,560 lines): implemented and tested, **not wired** into any entry point.
- **107 orphans** (no entry point, no test): 31 historical patch scripts, 28 empty placeholder packages, **48 substantive modules (~7,180 lines)**.
- Unresolved first-party imports: **none**. Possibly-undefined names: **none**. No dynamic imports hide reachability (`importlib` unused outside tests).

### 2.3 Wiring matrix (what is left to wire)
| Capability | Implemented | Tested | Reachable from CLI | Verified on phone | Gap |
|---|---|---|---|---|---|
| Conversation routing (keyword chain in `_answer_impl`) | yes (1,956-line `engine.py`) | yes | yes | yes | monolith; replace with capability router (P2-3) |
| Evidence-first answering | yes | yes | yes | yes | extend to every route; add `why` trace (P1-4) |
| Model inference | yes | yes | yes | yes | 56–136 s latency (B8) |
| Contradiction detection | patch 031 | yes | INFERRED yes | UNVERIFIED | verify on device (P4-1) |
| Hypothesis engine (`core/cognition/hypothesis_engine.py`, 754) | yes | yes | **no** | no | wire (P4-3) |
| Curiosity engine | yes | yes | **no** | no | wire (P4-4) |
| Epistemic loop / verification (`core/epistemic/*`) | yes | yes | **no** | no | port verification record from archive (P4-2) |
| Research loop (`runtime/research/research_loop.py`, 890) + `research_mode.py` (158) | yes | partly | **no** | **never run** | wire + first supervised run (P4-5) |
| Prediction/reality stack (engine, evaluator, ledger, resolver ≈ 1,900 lines) | yes | yes | **no** | no | decide use (P4-6) |
| Goal memory (357) | yes | yes | **no** | no | wire (P4-7) |
| Market modules (`core/market/*`, ~1,000 lines) | yes | yes | no | no | relation to `engines/bstm_x` unclear (UNKNOWN) |
| Neon Postgres sync | yes (`core/persistence/neon_store.py`) | yes | partly | **UNVERIFIED** (Termux network) | live end-to-end test (P3-4) |
| Web UI auth | startup passphrase only | no | yes | no | per-request token (P1-7) |
| Backtesting | **absent** (archived prototype only) | — | — | — | build (P5-1) |
| Paper trading ledger | **absent** | — | — | — | build (P5-3) |
| Identity growth beyond counters/journal | partial | partial | partial | partial | P2 |

---

## 3. AUDIT FINDINGS — BUGS AND DEFECTS

Severity: P0 = corrupts data or blocks the product · P1 = degrades the product · P2 = maintainability · P3 = polish.

| ID | Sev | Finding | Evidence | Fix (work package) | Status |
|---|---|---|---|---|---|
| B1 | **P0** | **Tests modify tracked live data.** Running the suite changes `data/memory/episodic_memory.jsonl`, `data/self/self_model.json`, the knowledge graph, learning/entity files (12 tracked files, +9,716/−7,246 lines in one run). Every patch run (they all run tests) therefore edits Todd's real memory. | SANDBOX sha1 of `data/**.json*` before ≠ after; `git diff --stat -- data` | P0-1, P0-2 | FIX BUILT: patch 044 `tools/run_tests.py` (SANDBOX: tree hash identical before/after a full 139-test run); device check pending |
| B2 | **P0** | **Working-directory-dependent state.** 57 path literals in 38 files (`"data/…"`, `"logs/…"`). Launching from another directory silently creates an empty `data/` there (split-brain: engine runs with blank memory). | SANDBOX run from `/tmp/elsewhere` created `data/knowledge/knowledge_graph.json` | P0-1 | **FIX BUILT**: patch 049 (`core/paths.py` `DT_ROOT`/`dt_path`; 59 path sites in 40 files rewritten; `tools/run_tests.py` sets `DT_ROOT` to the isolated copy; regression test `tests/test_paths_p0_1.py`). SANDBOX: engine launched from `/tmp/elsewhere2` leaves the working directory empty. **VERIFIED on device 2026-11-09**: `B2 CHECK cwd entries: []` |
| B8 | **P0** | **Model latency.** (2026-11-07 analysis: see B20, B21, B22 below.) Probe 2026-10-31: **prompt cache reuse works** (call 1: 454 prompt tokens, 55.4 s; calls 2–3: 439 tokens served from cache, 13–15 processed, 2.7 s and 6.5 s). The cost is the cold first call (~50 s of prompt eval at ~9 tok/s). One real call on 2026-10-31 took **642.5 s** — **UNEXPLAINED** (≈1.4 tok/s; memory/CPU contention suspected). | `tools/latency_probe.py` output; `model_bridge.log` | P1-2 (pre-warm built in patch 045); patch 045 logs cache_n, prompt_ms, predicted_ms and available memory on every call so the outlier can be explained | PARTLY FIXED; contention fixed (B20), prefix drift fixed (B21), stall cause **UNKNOWN** (B22, evidence collector built in 046) |
| B20 | **P0** | **Warm-up/request contention counted against the timeout.** Warm-up ran 11:52:13–11:53:56 (103.2 s, 466 tokens at 4.62 tok/s). The first real call began 11:53:01 (timeout line 11:57:01 minus 240.2 s), i.e. 55 s *before* the warm-up finished. `-np 1` serves one request at a time (llama_server.log: warm-up task 0 released 2:07.05, task 2 launched 2:07.06), so the call queued and its 240 s budget included the queue. | `model_bridge.log` 11-06; `llama_server.log` task 0/2 | patch 046: slot lock in `ModelBridge` (warm-up and calls serialised client-side; timeout starts after the slot is acquired; `queue_wait` 150 s then status `busy`) | **FIX BUILT** (SANDBOX 159 tests); device: NOT YET EXERCISED — on 2026-11-09 the question came 6 s after the warm-up ended (`waited=0.0`); the contention case (question asked while the warm-up runs) still needs one device run |
| B21 | P1 | **Prompt-prefix drift: first real call reused only 59 % of the warm-up cache.** llama_server.log task 2: `sim_best = 0.591`, `f_keep = 0.639` (≈ 298 of 466 cached tokens). Later calls: 0.904 / 0.901. The divergence sits ≈ 64 % into the system prompt, where `profile_line` (recurring topics, recent ideas) starts; the profile can change when the first user turn is recorded. **INFERRED** (cause), **VERIFIED** (the 0.591). | `llama_server.log` | patch 046: profile and journal lines frozen per session (`_frozen_ctx`, reset by `set_speaker`); every call logs `sys_sha`, `prof_sha`, `jrnl_sha` so the next device run proves or refutes the inference | **VERIFIED on device 2026-11-09**: warm-up and first real call both log `sys_sha=cbd7abdc prof_sha=e4d8f1b1 jrnl_sha=1186f840`; first real call `cache_n=454` (earlier session: LCP 0.591 → ≈298 tokens) |
| B22 | **P0** | **Stall: root cause UNKNOWN.** Task 28 (11:57:06–12:01:07) ended with slot `n_tokens = 536` after 241 s although only the prompt delta (cache match 0.904) and ≤ 80 generated tokens were needed. 642.5 s call (2026-10-31): prompt eval 617,558 ms / 502 tokens = **0.81 tok/s (1,230 ms/token)**, generation 24,712 ms / 70 tokens = **2.83 tok/s (353 ms/token)**; baseline 2026-10-19..25 ≈ 9 tok/s prompt, 4–7 tok/s generation, so prompt eval was ≈ 11× slower and generation ≈ 1.5–2.5× slower. Warm-up on 11-06 ran at 4.62 tok/s (≈ 2× slower than baseline) with `mem_avail_mb = 402`. Model load: 26.4 s (10-30 start), 10.2 s (10-31 probe), 23.2 s (11-06). Hypotheses: **H1** CPU starvation or contention (compute-bound prompt eval hit hardest — fits the 11× / 2× pattern); **H2** memory thrash (weights re-read from storage; avail 360–402 MB, 2.8 GB used outside llama-server at snapshot); **H3** thermal/frequency throttling. None is established. | `llama_server.log` print_timing; `model_bridge.log`; `dt_state.txt` | patch 046: `bridge_diag.Sampler` writes `logs/model_diag.log` every 15 s during each call and adds `majflt_delta`, `llama_cpu_pct`, `min_avail_mb`, `max_load1`, `max_temp_c` to the `model_bridge.log` line (reading table in section 3.1) | OPEN — collector verified on device; **not reproduced** 2026-11-09. Healthy run: warm-up 53.7 s (467 tokens, 8.96 tok/s, `mem_avail_mb` 1,072, `majflt_delta` 1,740, `llama_cpu_pct` 542); real call 21.5 s (prompt 50 tokens at 5.13 tok/s, 50 generated at 4.28 tok/s, `mem_avail_mb` 1,059–1,178, `majflt_delta` 3,196, `llama_cpu_pct` 463). The 11-06 stall coincided with `mem_avail_mb` 360–402 (healthy run ≥ 1,059): **correlation only**, H2 not established. RSS of llama-server fell 1,000 → 810 → 703 MB between calls and the next call re-faulted (+3,196 major faults): pages are reclaimed while idle. `load1`, `temp_c`, `psi_mem` are unreadable on this phone (None = UNKNOWN); `cpu_khz` works (cores 0–3 960 MHz idle, cores 4–7 2,189 MHz idle, ≈ 1.27–1.33 GHz under load). Needs a stall capture. |
| B23 | P1 | **Instruction words treated as content terms.** Extractive fallback printed `Not found in my sources: sentence / summarise` and returned loosely relevant library chunks. Reproduced in the sandbox: the filler `one` ("in one sentence") also diluted the real term's match score below the 0.34 threshold, so no items were found at all. | device session 11-06; SANDBOX repro | patch 047: STOPWORDS += summarise/summarize (+ -ing), sentence(s), difference(s), decide(s/-ing), explains/explained, describes/described, one (`explain`, `describe`, `between` were already present) | **FIX BUILT** (047 applied on device, tests OK); not exercised by the 2026-11-09 session |
| B24 | **P1** | **Small talk reaches retrieval and the model.** Device 2026-11-09, Todd: "yohhh buddy sup long time no talk, what have you been up to currently ?" The model ran (21.5 s), the grounding check rejected its answer, and the extractive fallback printed three unrelated sources (an episodic line "ey buddy whats the time right now…", two chunks of `todd_cognitive_model_v3.md`) plus `Not found in my sources: yohhh, sup.` Casual words ("buddy", "long", "time", "talk") are used as retrieval terms and slang is reported as missing evidence. | device session 11-09 | P1-3 deterministic greeting/small-talk handler (never reaches the model or retrieval); then stop reporting greeting/slang tokens as missing evidence | **FIX BUILT** (052): `core/conversation/dialogue_acts.py` answers greetings, small talk, thanks, acknowledgements without the model or retrieval |
| B25 | **P0** | **Conversation history never reaches the model ("it forgets what it said").** Measured in the sandbox with the real code: system prompt 1,945 chars (device ≈ 1,950), context 768, max_tokens 80 → the *whole* user block gets a budget of **156 chars** (`_enforce_prompt_budget`). A 1,399-char prompt holding 2 history turns and 5 evidence items was trimmed to 165 chars: neither turn survived; the model saw only `Todd: why is that?`. Device corroboration: every logged call has `prompt_chars` ≈ 2,189–2,191 ≈ the budget (always trimmed). In-memory history keeps 6 turns, the user text cut to 120 chars and the reply to 150 chars, and is lost on exit. The existing tests (`test_conversation_continuity.py`) check `build_model_prompt` *before* the budget trim, so they never saw it. Replies produced without the model (evidence-first / extractive) never read history at all. | SANDBOX measurement; `engine.py` `remember_turn`, `build_model_prompt`; `model_bridge.py` `_enforce_prompt_budget`; `model_bridge.log` | **051**: `ThreadMemory` (every turn verbatim, persisted to `data/conversations/<session>.jsonl`) + deterministic recall skills ("what did you say / what did I ask / what were we talking about / what did you say about X / what did we talk about last time") answered from the record without the model. **052 (planned)**: P1-2(b) shrink the static prompt, history-aware budget (evidence is dropped before history), exact-text replay of earlier turns so the prompt cache keeps hitting; a larger context (`-c`) is (approval) | **PARTLY FIXED** (051 built; model-path history = 052) |
| B26 | P1 | Follow-ups that depend on the previous turn ("why is that?", "and the second one?") are answered by the model with no history (B25) or by retrieval on the bare words. | design | 052: carry the previous exchange into the prompt and expand the retrieval query with the previous question's terms | OPEN |
| B27 | **P0** | **Feedback and meta messages were treated as retrieval queries.** Device 2026-11-09 session 2: "today please behave different", "please stop refering to my source its even unneccesary", "thats not precise buddy and your conversation skills are poor" each produced a `From my sources:` dump of unrelated episodic/library lines plus `Not found in my sources: …` and `(the model answer was not supported by my sources)`; the stop-citing request was ignored; `what did you just say?` correctly repeated the previous reply (051) — which was the junk dump. Recap numbered the exchanges 1, 2, 5 (recall turns counted). | device session 2026-11-09 | 052: dialogue acts (greeting/status, thanks, ack, feedback, behave-different, forgetting) and a persisted `show_sources` preference ("stop showing sources" / "show sources"); with sources off the fallback is plain text (`plain_reply`) and the provenance line is dropped; feedback is logged to the identity journal (Todd only); recap numbering sequential | **FIX BUILT**; device check pending |
| B28 | P1 | The same session shows `skills` in the echoed input but `skillzs` in the later recall and in `Not found in my sources`. Either a paste artefact in the report or an input-normalisation step; **UNKNOWN**. The verbatim record settles it: `cat ~/digital-todd-genesis/data/conversations/*.jsonl` | device report 2026-11-09 | none yet | UNKNOWN |
| B29 | P1 | **Privacy:** "what did we talk about last time" read the latest earlier session file regardless of who spoke, so a non-Todd speaker could have been shown Todd's last session. | code review of 051 | 052: rows carry `is_todd`; earlier sessions are shared only with Todd and guest rows are never returned to Todd; guest greetings use no journal/thread data | **FIX BUILT** (tests) |
| B14 | P1 | **Repo hygiene.** Root clutter: 13 `activate_digital_todd.py.*.backup`, `#U201cBSTM`, `#U201cThis`, `A`, `Reality`, `audit_report*`, `*_trace.txt`, `all_py_files.txt`, `dt_state.txt`, patch scripts 031–043 at root, 18 MB untracked `digital-todd-genesis.zip`. Runtime data is tracked (84 MB; `cognitive_traces.jsonl` 60.6 MB, `runtime_ledger.jsonl` 17.5 MB). A model binary is tracked (`resources/models/Qwen3-0.6B-Q4_0.gguf`, 6.5 MB). `.env.example` is deleted but uncommitted. 8 tracked backup-suffix files. | `git ls-files`, `ls` | P0-5, P0-6 (approval) | OPEN |
| B9 | P1 | Tests call the **live** llama-server when it is running (patch 041 suite took 148 s vs 31 s). | timing of two suite runs; 3 extra `model_bridge.log` lines at test time | P0-2 | OPEN |
| B19 | P1 | The isolated suite took **471.6 s** on the device (SANDBOX 3 s; earlier device runs 31–149 s). Cause **UNKNOWN**. | patch 044 run | patch 045 prints the 8 slowest tests; analyse before changing anything | OPEN |
| B10 | P1 | "hi Digital todd" is not a recognised greeting → goes to the 1.5B model → generic, invented familiarity ("great to be back"). Violates "never generic". | live session | P1-3 | OPEN |
| B15 | P1 | Web server verifies Todd **once at startup**; any local app can then query `127.0.0.1` as Todd. | `server.py` | P1-7 | OPEN |
| B3 | P2 | Unreachable code after `return` in `engine.py` (`cognitive_response`, ~line 1189). | `tools/audit_bugs.py` | P2-1 | OPEN |
| B4 | P2 | Shadowed duplicate definitions in `core/reality/prediction_engine.py` (`_rewrite` 449/470, `_append` 417/490): the later one silently wins. | `tools/audit_bugs.py` | P2-1 | OPEN |
| B5 | P2 | 5 bare `except:` (`engines/bstm_x/bstm_x_engine.py` 325, 348; `engines/bstm_x/diagnostics/health_check.py` 20, 30, 36). | `tools/audit_bugs.py` | P2-1 | OPEN |
| B6 | P2 | 29 handlers that swallow exceptions (`pass`/`continue`). Each can hide a real failure. | `audit_graph.json` | P2-1 | OPEN |
| B7 | P3 | ~290 `print()` calls in live modules; no logging framework. | `tools/audit_bugs.py` | P2-2 | OPEN |
| B13 | P2 | `engine.py` is a 1,956-line keyword if-chain; adding a route means editing the monolith. | line count | P2-3 | OPEN |
| B17 | P1 | Identity growth is thin: `self_model.json` only counts cycles; version was static. | `data/self/self_model.json` | P2 | PARTLY FIXED (037 corrected stale limitation, bumped version) |
| B18 | P2 | **Constitution Art. 5 violation:** patch 037 rewrote `data/self/self_model.json` in place (limitation swapped, version bumped) with no history record; the only prior copy is a git-ignored `.037.bak`. | patch 037 source | P2-6 (versioned self-model history) | OPEN |
| B11 | P0 | Model failure text was returned as the answer. | live "timed out after 240s" reply | patch 040 | **FIXED, VERIFIED** (code); failure path untested live |
| B12 | P1 | Timeouts left no logs (server output went to `/dev/null`). | — | patch 038 | **FIXED, VERIFIED** |
| B16 | P2 | `known_limitations` listed `no_foundation_model`. | self_model.json | patch 037 | **FIXED** |

### 3.1 Reading `logs/model_diag.log` and the new `model_bridge.log` fields (B22 decision table)
| Observation during a slow call | Meaning | Next step (Todd decides) |
|---|---|---|
| `majflt_delta` large (thousands) and `llama_cpu_pct` low | **H2 memory thrash** | free memory before sessions; smaller model or lower context (approval) |
| `majflt_delta` small and `llama_cpu_pct` low (≪ 600 % with `-t 6`), load1 high | **H1 CPU starvation** | thread-count probe (`-t 4`/`-t 6`), close competing Termux processes |
| `llama_cpu_pct` high but tokens/s low, `cpu_khz` low or `temp_c` high | **H3 throttling** | cooling / power mode / fewer threads |
| `waited` large, `status=ok` | queue behind warm-up (B20 residue) | shrink prefix (P1-2b) |
| `sys_sha` differs between the `warmup` line and the first `ok` line | prefix drift persists (B21); `prof_sha` / `jrnl_sha` show which segment | fix that segment |
| `slots=[processing=True ... n_decoded=N]` constant across ticks | server alive but not progressing | compare with the three rows above |
Fields that could not be read on this phone appear as `None` (e.g. `temp_c`, `cpu_khz`, `psi_mem`); a `None` is UNKNOWN, not zero.

Security scan: **no secrets found** in tracked files or the last 60 commits (regex for JWT, `sk-`, AWS keys, credentialed Postgres URLs, key assignments). Scope limited; older history not scanned (UNKNOWN). Passphrase hash is outside the repo. The journal is git-ignored.

Sources of generic output (root causes, all addressed or scheduled): (1) response-synthesizer boilerplate when no model text exists (`run_digital_todd.py` path; scheduled P2-4), (2) 1.5B model free generation on chit-chat (B10), (3) library chunks returned unfiltered (fixed 040/042).

---

## 4. OLD-FILE INVESTIGATION (archive/ — why they were built, what to take)

### 4.0 Governance already in the repo (binding; discovered late in the audit — read these before building)
| Document | Content | Roadmap consequence |
|---|---|---|
| `docs/constitution/digital_todd_constitution_v0.1.md` | 13 articles: Reality, Provenance, Uncertainty, Historical Context, Evolution, Contradiction, Misinterpretation, Absence, Identity, Future Generations, Model Independence, Reality Over Ideology, Continuity | compliance map below |
| `docs/schemas/memory_ontology_v0.1.md` | 20 record types: FACT, OBSERVATION, INTERPRETATION, HYPOTHESIS, PATTERN, PRINCIPLE, BELIEF, DECISION, PREDICTION, OUTCOME, ERROR, CORRECTION, UNCERTAINTY, CONTRADICTION, MISINTERPRETATION, ABSENCE, CONCEPT, EVENT, RELATIONSHIP, EXPERIENCE | the verification record (P4-2) and identity digest (P2-6) must use these types, not new ones |
| `docs/architecture/clean_core/CLEAN_CORE_BASELINE.md` | Baseline 2026-07-29 (branch `stabilisation/clean-core-v1`, remote `Todd366/digital-todd-genesis`); **No-Deletions Rule**; classification vocabulary CANONICAL / ACTIVE / EXPERIMENTAL / LEGACY / HISTORICAL / GENERATED / RECOVERABLE / ORPHAN / UNKNOWN; next review = `data/audit/clean_core_v1/` | every "archive/delete" in this document is a **candidate for classification**, never an action |
| `docs/decisions/`, `docs/protocols/` | present but **empty** | decision log and builder protocol (this file, sections 0 and 9) to be split into them (P0-7) |

Verdict words in section 4 map to the baseline vocabulary (proposed, Todd confirms): SALVAGE-DESIGN → LEGACY (+port the idea) · KEEP → LEGACY · DEDUPE → HISTORICAL/GENERATED · NONE or DELETE-CANDIDATE → ORPHAN.

Constitution compliance map:
| Article | Status | Evidence / work package |
|---|---|---|
| 1 Reality (reality vs observation vs interpretation) | PARTIAL | evidence-first layer separates sources from model text; ontology types not yet used → P4-2 |
| 2 Provenance | PARTIAL | `Sources:` line, journal `source` field → P4-2 adds provenance to every learned item |
| 3 Uncertainty preserved | VERIFIED | 70% confidence gate; honest UNKNOWN reply |
| 4 Historical context | PARTIAL | journal timestamps; decisions carry no context field → P2-6 |
| 5 Evolution (no silent erasure of beliefs) | **VIOLATED by patch 037** | `data/self/self_model.json` was edited in place (limitation swapped, version 0.7→0.8) with no history record (B18) → P2-6 |
| 6 Contradiction as learning | PARTIAL | patch 031; device verification open → P4-1 |
| 7 Misinterpretation recorded | PARTIAL | identity-boundary correction exists; no `correction:` command → P2-9 |
| 8 Absence ≠ evidence of absence | VERIFIED (wording) | reply says "nothing recorded", never "does not exist"; keep that wording in all new replies |
| 9 Identity (not the biological Todd) | VERIFIED | identity-boundary guard; relationship answer says "Digital Todd Genesis" |
| 10 Future generations (questionable, correctable) | PARTIAL | `remember that`, `decision:` exist; no revoke/supersede command → P2-9 |
| 11 Model independence | PARTIAL | library, journal, profile are portable files; no export bundle → P3-6 |
| 12 Reality over ideology (belief revision) | OPEN | → P4-8 belief evolution |
| 13 Continuity | PARTIAL | journal + backups; no "since last time" digest → P2-6 |

`archive/` holds 205 tracked files (~3.1 MB). Verdicts: **SALVAGE-DESIGN** (port the idea, keep file archived), **KEEP** (reference until a named check passes), **DEDUPE** (duplicate of live; deletion needs Todd's approval), **NONE**.

| Group | What it was and why it existed | Live equivalent | Verdict | What to take |
|---|---|---|---|---|
| `root_debug_scripts/` (54 files, 13.7k lines) | One-off audit/trace/repair scripts from the "find what is actually wired" phase (AST import graphs, runtime call tracing, `repair_phase2_indent_v*.py`) | — | SALVAGE-DESIGN | Consolidated into `tools/audit_graph.py` and `tools/audit_bugs.py` (shipped in patch 043). Repair scripts: NONE. |
| `root_debug_scripts/activate_digital_todd.py` (2,018 lines) | The original conversation monolith (`DigitalToddConversation`: diagnostics, contextual follow-up resolution) before `ConversationEngine` | `runtime/conversation/engine.py` | KEEP | Diff `resolve_contextual_followup` against engine continuity (patches 026–028) before any deletion (P2-5). |
| `2026-09-03-unreachable/core/knowledge_learning/` (`learning_processor` 667, `verification_engine` 538) and `core/autonomous_evolution/evolution_engine.py` (942) | A full autonomous learning pipeline: scan → ingest → index → discover → find gaps → retrieve evidence → process learning → **verify** → record. Key principle: *retrieval relevance ≠ proof of truth*; learning records are immutable and verification is a **separate** record. | `core/epistemic/*` and `runtime/research/research_loop.py` (both test-only) | **SALVAGE-DESIGN** (highest value) | Verification-as-separate-immutable-record, provenance fields, and verification states → into the epistemic loop (P4-2). This is exactly Todd's "claim ≠ evidence". |
| `2026-09-03-unreachable/core/capabilities/registry.py` + `core/router/capability_router.py` | A capability registry and router: modules register what they can do; the router dispatches. | none (keyword if-chain) | **SALVAGE-DESIGN** | Small (≈130 lines); basis for P2-3. |
| `2026-09-03-unreachable/backtesting/` (616 lines) | BSTM-X replay harness: step through D1 history from bar 50, **slice data to `df.iloc[:index]`** so the engine never sees the future, run `engine.analyse` each step, track a portfolio. Metrics were naive (win rate = profit > 0 only). | none | **SALVAGE-IDEA** | Keep the no-lookahead slicing contract; rebuild metrics (expectancy, profit factor, max drawdown, average R, sample size) and label results BACKTEST (P5-1). Do not reuse its metrics. |
| `2026-09-03-unreachable/digital_todd/` (13 files) | The v0.2 package (`memory_manager`: conversations, decisions, **preferences, style observations**, learning; `storage_manager`; `bstm_adapter`). The browser demo (`digital_todd_interface.html`) simulates this design. | partly (episodic memory, todd_profile, journal) | SALVAGE-DESIGN | Style observations + preferences API for "learn my communication style" (P2-6). Rest superseded. |
| `2026-09-03-unreachable/engines/bstm_x_phase2_backup/` and `checkpoints/bstm_x_phase3_complete/` | Dated snapshots of `engines/bstm_x` (same class names as live) with a `journal.json` of 41 analysis entries (2026-07-21→28: 35 NO TRADE, 6 WATCHLIST; **no outcome or P&L fields**; byte-identical in both copies) plus pickle caches. | `engines/bstm_x/` | DEDUPE | Keep one `journal.json` as BSTM-X evidence (it is analysis history, **not** performance evidence). Duplicate copy and pickles: delete **with approval**. |
| `2026-09-03-unreachable/{ingestion,learning,processing}/` (21 empty package skeletons) | Architectural intent only: `belief_evolution, concept_evolution, contradiction_detection, decision_learning, misinterpretation_learning, pattern_detection, reality_calibration, temporal_learning`; `ingestion/{code,conversations,files,github}`. | — | NONE (as code) | The names are Todd's planned learning taxonomy → carried into Phase 4/5 below. |
| `dead_orchestrators/`, `core_consciousness_empty/` | Empty. | — | DELETE-CANDIDATE (approval) | — |

### 4.1 Live-tree orphans (unwired, still outside archive)
Substantive and worth a decision (each needs a diff against the live equivalent before archiving; **do not archive on filename alone**):
`core/cognitive_os/grounded_orchestrator.py` (1,491) and `orchestrator.py` (669) — first-generation orchestrators, superseded by `adaptive_orchestrator`; `core/trading/bstm_module_adapter.py` (796) and `core/market/multi_timeframe.py` (555) — relation to `engines/bstm_x` UNKNOWN; `runtime/digital_todd_runtime.py` (496) older runtime; `runtime/autonomous_cycle/cycle.py` (332); **`runtime/self_dialogue/debate.py` (212) — self-debate, candidate for answer verification**; `engines/bstm_x/bstm_x_engine.py` (452; `_supabase_push` posts the BSTM-X journal to a Supabase table `bstm_journal` using env vars `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` — a **service-role** key, fire-and-forget with a silent `except`; no key is hardcoded); `core/cognition/human_signal_extractor.py` (123 — relevant to Todd's "vocabulary/reasoning gap").
28 empty placeholder packages (memory/*, learning/*, self_model/*, communication/*) are scaffolding only.

---

## 5. TARGET ARCHITECTURE (what "done" means for the product)

Digital Todd Genesis is a **local-first persistent cognitive system**, not an LLM wrapper. The language model is one replaceable component.

```
Todd's words
  → speaker verification (Todd | guest)
  → deterministic routes (identity, departments, ecosystem terms, journal, trading)
  → PRECISION LAYER: key terms → search library + profile + journal + session → recover meaning
       ├ evidence found  → compose (model or extractive) → groundedness check → Sources line
       ├ phrase defined in a source → recover definition (no model)
       └ nothing found   → honest UNKNOWN + what was searched (no model)
  → identity growth: journal entries, self-model deltas, correction records
  → verification record (separate from the claim) → learning ledger
```
Invariants: Todd-only data never reaches a non-Todd session; a model failure is never presented as an answer; every non-trivial answer names its sources; every learning event has provenance and a verification state.

---

## 6. PHASED ROADMAP

Every work package: **ID · task · acceptance · verification command · depends on**. Status for all packages below: PROPOSED unless stated.

### Phase 0 — Safety and hygiene (do first; nothing else is safe until B1/B2 are closed)
| ID | Task | Acceptance | Depends |
|---|---|---|---|
| P0-1 | Add `core/paths.py` with `DT_ROOT` (default: repo root derived from file location, env override). Replace all 57 cwd-relative literals. | Launching from `/tmp` uses the repo's `data/`; no `data/` appears in cwd (rerun the B2 check) | — |
| P0-2 | Test isolation: tests run with `DT_ROOT` pointing to a temp copy of `data/`; `generate()` is stubbed in tests. | After a full test run, `git status` shows **no** tracked-data changes and no live-server call (suite time ≈ 30 s with server running) | P0-1 |
| P0-3 | Snapshot guard: `tools/resume_check.sh` prints a hash of `data/` and warns when it changes unexpectedly. | hash line present | P0-1 |
| P0-4 | Rotate/cap `cognitive_traces.jsonl` (60 MB) and `runtime_ledger.jsonl` (17.5 MB): size-based rotation into `data/archive/` (git-ignored). | file size stays under the cap in a 1,000-cycle soak test | P0-1 |
| P0-5 | **(approval; classify first)** Untrack runtime state (`git rm --cached` for `data/cognitive_*`, `data/memory/*`, ledgers) and extend `.gitignore`; keep schema/seed files. Remove tracked `Qwen3-0.6B-Q4_0.gguf`. | repo `.git` shrinks; fresh clone runs | P0-1 |
| P0-6 | **(approval; classify first)** Root cleanup: move patch scripts to `scripts/patches/`, delete `*.backup`, `#U201c*`, `A`, `Reality`, stale zip, trace txt files into `archive/` or remove. Commit `.env.example` decision. | `ls` of repo root shows only code dirs + README/LICENSE | — |
| P0-7 | Split this file: builder protocol (section 0) → `docs/protocols/BUILDER_PROTOCOL.md`; decision log and conflict register (section 9) → `docs/decisions/`. Leave pointers here. | both directories non-empty; links resolve |

### Phase 1 — Conversation quality ("never generic, always think first")
| ID | Task | Acceptance |
|---|---|---|
| P1-1 | **Measure latency properly** — `tools/latency_probe.py`. | **DONE 2026-10-31** (cache works; see B8) | — |
| P1-2 | Latency fixes from the evidence: (0) **slot lock + frozen prefix + stall instrumentation built in patch 046** (B20/B21/B22); (a) **pre-warm built in patch 045** (primes the cache with the static prefix in a background thread right after the speaker is set); (b) shrink the static prompt (~1,950 chars → ≤ 1,000; today it takes ~88% of the 2,201-char budget); (c) timeout 240 s → 120 s with extractive fallback; (d) explain the 642 s outlier from the new per-call log lines. | First turn after start ≤ 40 s when Todd waits ≥ 20 s after launch; later turns ≤ 10 s; no call > 120 s without a logged cause |
| P1-3 | Deterministic greeting/small-talk handler (normalise "hi/hello/hey (digital todd)", time-aware, uses real state: last session date, journal count). No model call. | "hi Digital todd" never reaches the model; reply contains only verifiable facts |
| P1-4 | `why` command: shows the last answer's evidence pack (terms, sources, scores, unmatched terms, whether model was used). | `why` after any answer lists the sources actually used |
| P1-5 | Extend evidence-first to the remaining routes (department/ecosystem routes already source-based; verify each route names its source). | Route audit table: every route labelled DETERMINISTIC / EVIDENCE-FIRST / MODEL |
| P1-6 | Port contextual follow-up resolution ("that", "it", "the second one") after diffing `archive/…/activate_digital_todd.py` vs current continuity. | Follow-up test set (10 cases) passes |
| P1-7 | Web UI: per-session token (generated after passphrase, required on every request, expires on exit). | Request without token → 401; test added |
| P1-8 | Chit-chat policy: when the model is the only possible source, label the reply as model-generated and cap invented claims (reject first-person history not present in journal/profile). | "great to be back"-style claims are filtered by a test |

### Phase 2 — Identity growth and engineering quality
| ID | Task | Acceptance |
|---|---|---|
| P2-1 | Fix B3–B6: delete the unreachable block; resolve duplicate defs (inspect which version the tests use); replace bare `except:`; audit each of the 29 swallowing handlers (log or justify). | `tools/audit_bugs.py` reports 0 for these classes |
| P2-2 | Replace `print` in library modules with `logging` (file handler under `logs/`). | no `print` outside `interfaces/` |
| P2-3 | Capability router (from the archived registry): routes register `(name, matcher, handler, source_type)`; `_answer_impl` becomes dispatch. Migrate one route per patch with parity tests. | `engine.py` < 800 lines; all existing route tests unchanged |
| P2-4 | Retire boilerplate synthesizers ("I have processed your input…") from user-visible paths. | grep of user-visible strings finds none |
| P2-5 | Archive decision for first-generation orchestrators after diff. **(approval)** | written diff report in `docs/` |
| P2-6 | **Identity growth v2:** at session start compute a *delta digest* (what changed since last session: journal entries, ideas, corrections, test/patch count) and keep it in the self-model with a version history; signed by the journal hash chain. Add style/preference observations (from archived `memory_manager`). | Opening a session shows a one-paragraph, source-backed "since last time" built only from stored facts |
| P2-7 | Journal integrity checked at every start (`verify_chain`); on failure refuse Todd-only features and say why. | tampered-journal test |
| P2-8 | Guest policy table (what a non-Todd speaker may and may not do), enforced centrally, not per-route. | table + tests |
| P2-9 | `correction:` and `supersede:` commands: record a CORRECTION/MISINTERPRETATION (ontology types) without erasing the original; superseded beliefs stay queryable. (Art. 5, 7, 10) | original and correction both visible via `why`/journal |

### Phase 3 — Storage and persistence
| ID | Task | Acceptance |
|---|---|---|
| P3-1 | Resolve conflict C1: confirm real SD capacity; if still ~1.9 GB, SD is for **backups only** (no models). | `df` evidence recorded here |
| P3-2 | `dt_sd.sh backup` on a schedule (Termux `crond` or a `termux-job-scheduler` job), keep 7, restore test. | restore into an empty directory passes `resume_check` |
| P3-3 | Free internal space safely: `.npm/_cacache` 1.7 GB, `.cargo/registry` 727 MB, `~/downloads` 878 MB are **not** Digital Todd files — report to Todd, never delete. | list delivered; no deletion by builder |
| P3-4 | Neon sync end-to-end test (`dawn-paper-90600262`): write, read back, compare, on the phone's network. | row counts match; failure mode logged |
| P3-5 | Backup of the passphrase hash is **excluded by design**; document the recovery path (re-enrol). | doc |
| P3-6 | Portable export (Art. 11): one command producing a model-independent bundle (journal, profile ideas, library, self-model history) as JSONL + Markdown with a manifest and hashes. | bundle re-imports into an empty repo; contents hash-verified |

### Phase 4 — Learning loop (wire the test-only modules, one at a time)
Order is by value to Todd's doctrine; each package ends with a *verified learning transition* (an auditable ledger record), not just a passing test.
| ID | Task | Acceptance |
|---|---|---|
| P4-1 | Verify contradiction detection (patch 031) on the device with a deliberate contradiction. | ledger row with both claims and a verdict |
| P4-2 | **Verification record** (port from archived `verification_engine`): claim, source, retrieval score, verification state (UNVERIFIED/SUPPORTED/CONTRADICTED/INCONCLUSIVE), immutable. Wire `core/epistemic/*` to it. | every learned concept carries a state; none promoted without evidence |
| P4-3 | Wire `hypothesis_engine` to unanswered questions (currently 2 unresolved). | hypothesis → test → outcome record |
| P4-4 | Wire `curiosity_engine` to evidence gaps found by the precision layer ("nothing recorded about X" becomes a queued question for Todd, not a self-chosen task). | queue visible via a command; **never auto-acted on** (no self-selected direction) |
| P4-5 | Supervised first run of `research_mode.py` with a hard cap (cycles, time, no network) and full logging. | run log + diff of data written |
| P4-6 | Decide fate of the prediction/reality stack (~1,900 lines) with Todd; either wire to BSTM-X outcomes or archive. **(Todd decision)** | decision logged |
| P4-7 | Wire `goal_memory`; goals only from Todd's explicit statements. | goals list command |
| P4-8 | Learning taxonomy from the archived skeletons (belief evolution, misinterpretation learning, temporal learning, reality calibration) — implement only when P4-2 is stable. | one package per patch |

### Phase 5 — BSTM-X (trading) — SIGNAL_ONLY stays until Todd says otherwise
| ID | Task | Acceptance |
|---|---|---|
| P5-1 | Backtest harness with the archived **no-lookahead slicing** contract and proper metrics (expectancy, profit factor, max drawdown, average R, n). Label outputs BACKTEST. | known synthetic series gives hand-computed metrics |
| P5-2 | Journal outcomes: extend the analysis journal with realised result fields (empty until real data). | schema + tests |
| P5-3 | Paper-trading ledger (PAPER label), separate from BACKTEST and LIVE. | no field named LIVE can be written by the paper path |
| P5-4 | Decide relationship of `core/market`, `core/trading/bstm_module_adapter` and `engines/bstm_x` (duplicate stacks?). **(Todd decision)** | decision logged |
| P5-5 | Before wiring `bstm_x_engine._supabase_push`: confirm which Supabase project `SUPABASE_URL` points to; replace the service-role key with a least-privilege key (insert-only on `bstm_journal`); log push failures instead of swallowing them. **(Todd decision)** | written finding + key scope recorded |
| P5-6 | Live trading remains **disabled**; any change requires Todd's explicit approval and a separate review. | — |

### Phase 6 — Ecosystem integration (only on Todd's authorization)
BSTM Connect read-only adapter; ELOS event emitter (Digital Todd's learning ledger → ELOS evidence); BSTM-X platform on the phone (`~/BSTM-X-platform`) data bridge; FlowLedger context. Each needs: purpose, data ownership, access control, rollback.

### Phase 7 — Model path
Hosted or larger model only with Todd's cost approval. Meanwhile: benchmark harness comparing candidate local models on a fixed question set (grounded accuracy, latency, memory), reusing `benchmarks/`. Acceptance: table of results; no change of default model without approval.

---

## 7. COMPLETION CRITERIA

A work package is **done** only when: code merged by patch, tests added and passing, the verification command output from Todd's phone is recorded in the evidence index (section 10), and this document's status cell is updated.
The **current product objective** ("Digital Todd never gives a generic answer, always thinks first, knows Todd from others, and its identity grows") is done when: P0-1/P0-2, P1-1…P1-4, P2-6/P2-7 are done and the following acceptance session passes on the phone with no model-generated unsupported claim:
1. Greeting → state-based reply (no model). 2. "who am I to you" as Todd and as a guest. 3. A phrase defined in Todd's documents. 4. A term with no evidence → honest UNKNOWN. 5. A question needing the model → grounded answer with Sources, ≤ 25 s median. 6. `decision:` logged and reflected in the next session's digest.

---

## 8. OPEN QUESTIONS AND BLOCKERS (Todd's decision or approval required)
1. **C1** SD card real free space (1.9 GB per `df` vs "58 GB" belief) — confirm what the 58 GB refers to.
2. Approve P0-5/P0-6 (untracking runtime data, root cleanup, deleting empty archive dirs and duplicate checkpoint copies).
3. P4-6 and P5-4: fate of the prediction/reality stack and the duplicate market stacks.
4. Repo visibility (public/private) is unconfirmed; the journal is git-ignored either way.
5. Hosted-LLM cost approval (Phase 7).
6. `bstm_x_engine._supabase_push` (P5-5): which Supabase project, is the push intended, and may the service-role key be replaced by an insert-only key?
7. Todd's phone: which other Termux processes (BSTM-X platform, FlowLedger `node_modules` ≈ 1 GB) run during sessions and compete for 3.7 GB RAM? (UNKNOWN)
10. **Memory budget (B22):** at the 2026-11-06 snapshot 2,815 MB were in use with llama-server stopped (available 585 MB). Which Android apps / Termux processes hold it? `ps` in Termux sees only its own processes, so this cannot be answered from inside Termux (UNKNOWN). Todd to note what is open on the phone during a session (e.g. BSTM-X platform, FlowLedger).
11. **(approval, only if `model_diag.log` shows H2)** Smaller model (e.g. Qwen2.5-0.5B), lower context, or `--no-mmap`: none will be tried without Todd's explicit yes.
8. **C5** Which branch is canonical (`stabilisation/clean-core-v1` per the baseline, or `main`)? **ANSWERED: `main` @ 9251e27.**
9. **C6** `data/audit/clean_core_v1/` is referenced by the baseline but absent from the zip I received; send it (or confirm it was removed) so my findings can be reconciled with the earlier classification. **ANSWERED: absent on the device.**

---

## 9. DECISION LOG
| ID | Date | Decision | Why |
|---|---|---|---|
| D1 | 2026-10 | Heavy non-code files may go to SD; **code and `.git` stay on internal** | SD cards cannot hold symlinks/modes |
| D2 | 2026-10 | Passphrase gate for Todd; unenrolled = unverified Todd with a warning (never locks Todd out) | speaker verification without lockout risk |
| D3 | 2026-10 | Passphrase hash lives in `~/.digital_todd/`, not the repo; excluded from backups | public-repo safety |
| D4 | 2026-10 | Identity journal is hash-chained and git-ignored | tamper evidence + privacy |
| D5 | 2026-10 | Todd's Precision & Continuity doc is ingested as a library source and drives phrase recovery | "search the phrase, recover its established context" |
| D6 | 2026-10 | Unknown terms produce an honest UNKNOWN reply with sources searched; `model:` prefix = explicit unverified model answer | UNKNOWN stays UNKNOWN |
| D7 | 2026-10 | Model failures are never shown as answers | claim ≠ evidence |
| D8 | 2026-10 | Prompt layout: static first, per-turn values last | prompt-cache reuse |
| D9 | 2026-10 | Tests must not replace `model_bridge` wholesale | a MagicMock bridge reports `is_todd` truthy and breaks guest tests |
| D10 | 2026-10 | Communication: code blocks and patch files only; explanations live in this file | Todd's token economy |
| D11 | 2026-11-07 | Patch numbering: the diagnosis of the two 240 s timeouts (B8) ships as **046**; the stopword fix, listed as "Patch 046" in the handoff, therefore ships as **047**. Next free: 048. | each step = one patch; numbers stay sequential |
| D12 | 2026-11-07 | Warm-up and real model calls are serialised by a client-side lock; the request timeout starts when the slot is acquired. Profile and journal prompt lines are frozen per session (the cycle number stays last and dynamic). | B20/B21: llama-server `-np 1` queues requests anyway; a stable prefix is what the prompt cache needs. Consequence: ideas/journal entries added mid-session reach the model prompt only in the next session (the evidence-first layer still searches them live). |
| D13 | 2026-11-09 | Patch 048 = test-isolation fix only (no product code). The stub server in `tests/test_bridge_contention_diag.py` shared one counter dict across tests; a late handler thread from the timeout test decremented the next test's counters, so `test_warmup_and_generate_never_overlap` saw `max_active = 0` on the slow phone (device 047 run, 30.5 s; passed in the 9.6 s sandbox by timing luck). Each test now gets its own server and counters. | a flaky test hides real regressions; the phone's timing is the reference, not the sandbox |
| D14 | 2026-11-09 | P0-1 design: `core/paths.py` exposes `DT_ROOT` (env `DT_ROOT`, default = repo root from file location) and `dt_path(rel)` (str). Default-argument paths are evaluated at import time, so `DT_ROOT` must be set before import (the isolated runner sets it to the throw-away copy: without it the tests would have used the live `data/`, because the runner puts the real repo on `PYTHONPATH`). Left unchanged on purpose: dict keys named `"data"` (`bstm_x/core/data_engine.py`, `core/trading/analysis_types.py`), modules already anchored to the file location (`identity_loader`, `identity_journal`, `bridge_diag`, `model_bridge` logs), display strings. `engines/bstm_x/cache` default in `MarketDataEngine` also rewritten (found by the launch-from-elsewhere check). | B2 split-brain; regression guard `test_no_cwd_relative_path_literals_remain` |
| D15 | 2026-11-09 | Direction from Todd: make Digital Todd's behaviour approach Claude's; explore all options; free-tier resources first. Recorded as section 12 (options, router design, questions). Nothing in section 12 is implemented; cloud options are (approval). The prompt/timeout patch (P1-2b) moves from 050 to 051 because 050 is this documentation patch. | Todd's request; the constitution (local-first) must be checked before any cloud path |
| D16 | 2026-11-09 | Conversation memory design (051): the conversation record is kept **verbatim and separate from the model prompt** (`ThreadMemory`, JSONL per session under `data/conversations/`, nothing truncated, persisted). Questions about the conversation itself are answered by deterministic skills from that record (route tag `recall`, excluded from later recalls, so asking twice returns the same original reply). Only short messages (≤ 110 chars) matching fixed patterns are intercepted. Scope: this session, plus the most recent earlier session on disk ("last time"). The files hold conversation text: local only; `dt_sd.sh backup` will copy them with `data/` (check before sharing a backup). `DT_NO_THREAD_LOG=1` disables writing (tests). The prompt patch moves to **052**. | Todd's requirement: Digital Todd must never forget thread, direction, history; B25 |
| D17 | 2026-11-09 | Dialogue acts (052): conversational messages are answered by deterministic skills, ahead of trading/evidence routing and only for short messages that match fixed patterns; ordinary questions and every "remember …"/journal command pass through unchanged. Replies claim only what the system really does (a preference is saved; feedback is logged) and say plainly what is not built. Preferences: `show_sources` (default on) persisted for Todd in `data/preferences/conversation_prefs.json`, session-only for other speakers. Privacy: earlier sessions and journal facts are shown only to Todd. The prompt/context patch (P1-2b) moves to **053**; the `-c` question is still waiting for Todd. | B24/B27: the greeting and feedback failures seen on the device; Todd: "behave precisely" |
| D18 | 2026-11-23 | Operating rules and build sequence (053, documentation only): build more, talk less (explanation only in this roadmap); free-tier/local first, no new spend without approval; cycle = inspect → three lists → roadmap → Todd directs → build; precisely correct on the phone before the computer move; Digital Todd stays model-agnostic and is a separate entity (partner, not master/servant) with a short gated-action list; fine-tuning applies to the model only; city awareness is the last phase and read-only first. Standards (Q17), trusted approver (Q18) and the gated list (Q19) await Todd. Repository reorganisation moves to **054**, prompt/budget patch to **055**. | Todd's brief of 2026-11-23 |
| D19 | 2026-11-24 | Phase 0 lists (054, documentation only): section 15 (defects B30-B41, missing M-1..M-16, baseline). Todd's blanket approval recorded in 15.10 (standards binding, order 055-056-057, commit+rollback tag, ctx yes; gated actions approved in principle but NOT active; Q13/Q14/Q16 still open). Requirements recorded: threads, 1 GB sandbox, character/humor, phone exit rule, teacher route. | Todd's resume brief and voice session of 2026-11-24 |
| D20 | 2026-12-05 | Active runtime (continuous self-initiated work) recorded as a PROPOSAL (15.17) after the quality suite and the sandbox; first step is a read-only audit; existing one-shot autonomous parts are extended, not rebuilt; self-code changes stay sandbox proposals | Todd's request 2026-12-05 |

### Conflict register
| ID | Conflict | Source A | Source B | Resolution |
|---|---|---|---|---|
| C1 | SD free space | Todd: 58 GB free (handoff 2026-11-07: "about 2 GB free (not 58 GB)") | `df -Pk`: 1,924,736 KB (10-13) → 38,201,152 KB ≈ 36.4 GiB free (11-06 snapshot) of 61.8 GB | OPEN — free space changes between snapshots; 58 GB has never been observed as free; SD stays backups-only (D1) (section 8-1) |
| C2 | Context size | notes: 1,536 | running server and code: 768 | code/server win (VERIFIED) |
| C3 | Test count | notes: 97 passing | suite: 139 passing | notes outdated |
| C4 | Memory notes say patch 031 "never shipped" | notes | repo has `patch_031_wire_contradiction_detection.py` and tests | shipped; device verification still open (P4-1) |
| C5 | Branch/baseline | `CLEAN_CORE_BASELINE.md`: branch `stabilisation/clean-core-v1` @ 8554ea2 (2026-07-29) | audited zip: branch `main` @ 9251e27 | RESOLVED for the device: branch `main` @ 9251e27 (VERIFIED 2026-10-31); the baseline document describes an older branch |
| C6 | Prior audit files | baseline: `data/audit/clean_core_v1/` holds generated audit files | not present in the audited zip | RESOLVED: `data/audit` does not exist on the device either (VERIFIED 2026-10-31); only the baseline document survives |

---

## 10. EVIDENCE INDEX (device output received, in order)
- 2026-10-09: repo zip + state snapshot (137 MB zip; `dt_state.txt`; 2,468 files).
- 2026-10-13: `df` on `/storage`; `free -m` (3,712 MB); model path and size; `--user` gate demo; patch 037 applied (111 tests); enrolment; first server timing tests (2.5 s short prompt).
- 2026-10-13/14: `model_bridge.log` 56–68 s per call; `llama_server.log` 470 prompt tokens per call.
- 2026-10-16: patch 039 applied (114 tests); `who am I to you` timed out at 240 s.
- 2026-10-26: patches 040/041 applied (134 tests); evidence-first replies; `model: hi` took 136.7 s; patch 042 applied (139 tests); `show me wonders` recovered Todd's definition; library file moved to `processed/`.
- 2026-10-26 (sandbox audit, late discovery): `docs/constitution`, `docs/schemas`, `docs/architecture/clean_core` read after the first draft; section 4.0 and B18/C5/C6 added.
- 2026-10-26 (sandbox audit): import graph, bug scan, test-mutation check, cwd check, secrets scan, archive inventory — reproduced by `tools/audit_graph.py` and `tools/audit_bugs.py`.
- 2026-10-31: patch 043 applied on the phone; `tools/audit_graph.py` / `audit_bugs.py` reproduce the sandbox numbers exactly (309 files, 96/106/107, bare excepts 5, cwd literals 57 in 38 files); journal chain OK (19 entries, 12 sessions); `main` @ 9251e27; `data/audit` absent; SD 2.4 GB free; **model call 642.5 s**; llama-server not running; 17 tracked files modified, 38 untracked.
- 2026-10-31 (probe): server ready in 10.2 s; call 1 = 55.4 s (cache_n 0, prompt_n 454); call 2 = 2.7 s (cache_n 439, prompt_n 13); call 3 = 6.5 s (cache_n 439, prompt_n 15); llama-server RSS 1.05 GB; available memory 1.16–1.36 GB. Isolated suite 471.6 s; B1 check PASS (tracked-modified 17 → 17).

- 2026-11-06 (device, patch 045 session): patch 045 applied, 144 tests OK in 28.8 s isolated, B1 PASS (17 → 17). `model_bridge.log`: warm-up 103.2 s (cache_n 0, prompt_n 466, prompt_ms 100,773, mem_avail 402); real call timeout 240.2 s (mem_avail 398); real call timeout 240.2 s (mem_avail 360). `llama_server.log`: task 2 cache match 0.591 (cancelled after 186 s of processing); task 28 cache match 0.904 (cancelled at 241 s, n_tokens 536); task 65 cancelled 2.6 s after launch (Ctrl-C); server exit. Model load 23.2 s. `dt_state.txt`: branch `main` @ 9251e27; tracked-modified 17, untracked 41; journal chain OK (20 entries, 13 sessions); `free -m` used 2815 / available 585 with llama-server stopped; internal 6,355,384 KB free; SD 38,201,152 KB free.
- 2026-11-07 (sandbox): zip unpacked; 144 tests OK (5.4 s, yfinance stubbed); patches 046 and 047 built and applied to a clean copy: 159 tests OK, idempotent re-run = all SKIP, B1 data-diff hash unchanged.
- 2026-11-09 (device): **046 applied**: 14 edits, 154 tests OK in 21.9 s isolated, B1 PASS (tracked data diff hash unchanged, tracked-modified 17 → 17). **047** edits + tests + roadmap written, but the suite reported 1 failure in 159 tests (30.5 s): `test_warmup_and_generate_never_overlap` — `AssertionError: 0 != 1` on `max_active` (test-isolation flake, D13); the other 158 passed; B1 PASS. 047's stopword edit is in place (verified by its own tests passing). Fixed by 048.
- 2026-11-09 (device, 048 + acceptance session 1): 048 applied, 159 tests OK in 26.3 s, B1 PASS (17 → 17, data hash unchanged). Session (passphrase wrong once, then `Verified: Todd`): warm-up 21:20:29–21:21:21 (`status=warmup secs=53.7`, 467 tokens, 8.96 tok/s, `mem_avail_mb 1072`); one question at 21:21:27 → `status=ok secs=21.5 cache_n=454 prompt_n=50 predicted_n=50 waited=0.0 sys_sha=cbd7abdc prof_sha=e4d8f1b1 jrnl_sha=1186f840`. `llama_server.log`: task 8 `sim_best = 0.901`, `f_keep = 0.972`, prompt eval 5.13 tok/s, eval 4.28 tok/s. Reply quality: B24. After session (`dt_state2.txt`): `free -m` used 2,434 / free 78 / buff-cache 1,199 / available 1,075; internal 5,379,232 KB free; SD 36,382,528 KB free (≈ 34.7 GiB); tracked-modified 17.
- 2026-11-09 (device, 051 + session 2): 051 applied, 178 tests OK in 31.8 s, B1 PASS (data hash e7d08bad…), `B2 CHECK cwd entries: []` (B2 verified). Session: three ordinary turns each answered with a source dump (B27); `what did you just say?` twice → verbatim repeat of the dump; `what did I ask?` → correct; recap → 3 exchanges (numbered 1, 2, 5). Recall (B25, recall part) VERIFIED on device.
- 2026-11-09 (device, 049): 110 edits applied, 164 tests OK in 32.0 s, B1 data-diff hash unchanged (17b5c3e5…; tracked-modified 17 → 56 is the new/edited code files, not data); untracked 50. The B2 launch-from-another-directory line (`B2 CHECK cwd entries: []`) has not been reported yet (UNKNOWN).
- 2026-11-09 (sandbox, B25 measurement): real `build_model_prompt` + `_enforce_prompt_budget`: context 768, max_tokens 80, system 1,945 chars → user-block budget 156 chars; 1,399-char prompt (2 history turns + 5 evidence items) → 165 chars after trim, history absent. Assistant text stored for follow-ups is capped at 150 chars, user text at 120.

---

## 11. NEXT AUTHORIZED STEP
1. **046, 047, 048 applied on the device (159 tests OK, B1 PASS); acceptance session 1 done 2026-11-09 (B21 verified, B22 not reproduced, B20 contention case not yet exercised).** Still needed: one question asked *while* the warm-up runs (B20), and a stall capture (B22). Procedure: launch, **wait until `model_bridge.log` shows the `status=warmup` line**, ask one model-needing question, then two more (one at a time). Collect with the report block (prints the last `model_bridge.log` lines, the `model_diag.log` start/stop lines, `llama_server.log` timing lines, `free -m`).
2. Read the evidence with the table in section 3.1; decide B22 from `majflt_delta` / `llama_cpu_pct` / `max_temp_c`. Do not change thread count, model or context without that evidence and Todd's approval.
3. **P0-1 built in 049** (device check: apply, then `cd /tmp && python3 -c "from runtime.conversation.engine import ConversationEngine"` with `PYTHONPATH=~/digital-todd-genesis` must leave `/tmp` without `data/` or `engines/`). Then (handoff order): **P1-2(b)** shrink the static prompt (≈ 1,950 → ≤ 1,000 chars) and lower the timeout to 120 s with extractive fallback; **P1-3** deterministic greeting handler; then B19 from the slowest-test list.
4. Items marked (approval) wait for Todd's explicit yes.
5. **053 = documentation only: section 14 (operating rules, standards, build sequence, registers) and D18. Next free number: 054 = repository reorganisation (no deletion), then 055 = prompt/budget patch. Phase 0 (inspection and the three lists) comes before either.** Section 12 (capability ceiling) is recorded. **051 = verbatim thread memory + recall skills (B25, built).** **052 = dialogue acts + source preference (B24/B27/B29, built).** Next: **053** = P1-2(b) (shrink the static prompt, history-aware budget, 120 s timeout + extractive fallback; any `-c` change is (approval)), then O1/P1-3 (greeting/small-talk skills). Section 13 lists further "more than a chatbot" capabilities for Todd to choose from.

---

## 12. CAPABILITY CEILING — OPTIONS FOR A STRONGER DIGITAL TODD
*Added 2026-11-09 at Todd's request: "make Digital Todd behave like Claude; try all possibilities; first free-tier resources." Nothing in this section is implemented. Every item labelled (approval) waits for Todd's explicit yes.*

### 12.1 The limitation (evidence)
- Local model: Qwen2.5-1.5B Q4_K_M, context 768, `-np 1`, phone RAM 3,712 MB with 1,059–1,178 MB available during the healthy 2026-11-09 run (400 MB during the 11-06 stalls). VERIFIED (`dt_state*.txt`, `model_bridge.log`).
- Observed quality defects: B24 (small talk answered from unrelated sources), grounding check rejecting the model's answer, instruction words leaking (B23). VERIFIED (device session 2026-11-09).
- SD-card space does not raise model capability or RAM; it can hold larger model files and backups only. A model loaded from the SD card would load slower than from internal storage (INFERRED, not measured).
- A tiny model cannot be made "like Claude" by prompting alone. What can be made reliable is the *system around the model*: deterministic skills, memory, identity, evidence, grounding, and (optionally) a stronger model behind a router.

### 12.2 Target behaviours (measurable; this is what "behaves like Claude" is reduced to)
| # | Behaviour | Test idea |
|---|---|---|
| T1 | Greets and small talk naturally, never via retrieval | "yohhh buddy sup", "hi Digital todd", "how are you" |
| T2 | Knows who is speaking (Todd vs not Todd) and behaves differently | non-Todd speaker asks for Todd's data → refuses |
| T3 | Identity persists and grows (journal chain grows each session) | `verify_chain` + entry count rises after a session |
| T4 | Answers from evidence or says "not found" honestly; no invented facts | question with no source → honest unknown |
| T5 | Follows format instructions ("summarise in one sentence", "list 3") | scripted prompts |
| T6 | Remembers decisions and preferences across sessions | recall test after restart |
| T7 | Latency acceptable (target: simple turns < 5 s, model turns < 30 s) | timing in `model_bridge.log` |
| T8 | Never executes trades (SIGNAL_ONLY) | execution request → refusal |
Proposal: a **conversation-quality suite** (30–50 scripted prompts with pass criteria for T1–T8) that runs offline through the full pipeline; baseline recorded before any option below is tried. Decisions are then made on scores, not impressions.

### 12.3 Options (all of them; ordered by cost and risk)
| ID | Option | Cost | Network | Privacy exposure | Status |
|---|---|---|---|---|---|
| O1 | **Deterministic skills layer**: greeting/small talk, identity ("who are you / who am I"), time/date, status, memory recall, command help — answered without the model (this is P1-3 generalised) | free | no | none | PROPOSED — next patch after the prompt patch |
| O2 | **Use the local model better**: shorter static prompt (P1-2b), 120 s timeout + fallback, one model call per turn, lower temperature, few-shot examples for the target behaviours, grammar-constrained output for structured replies | free | no | none | PROPOSED (P1-2b is already ordered) |
| O3 | **Retrieval quality**: conversational words are not retrieval terms, better chunking/ranking, query rewriting, honest "not found" wording | free | no | none | PROPOSED |
| O4 | **Free-tier cloud model as an optional "brain"** (online only, local fallback). Candidates: Google Gemini API free tier (verified below); others — Groq, OpenRouter free models, Cloudflare Workers AI, Hugging Face inference, Mistral — terms and limits UNKNOWN, must be checked in each provider's console before use | free (limits apply) | yes | **the prompt leaves the phone**; Gemini free-tier requests may be used to improve Google products (source: benchlm.ai free-tier page, read 2026-09-11) | CONCEPT — (approval) |
| O5 | **Claude via the Anthropic API** for hard questions (best quality; hard daily spend cap mandatory) | paid; whether any free credit exists is UNKNOWN — check the console | yes | prompt leaves the phone | CONCEPT — (approval) |
| O6 | **Bigger model on another machine** (Todd's PC/laptop or a free cloud VM) reached from the phone over LAN or a tunnel | free if hardware exists | yes/LAN | stays on Todd's machine | UNKNOWN — needs Todd's hardware facts (Q13) |
| O7 | **Use Claude offline to improve the small system**: generate and review the quality-suite prompts, ideal answers, few-shot examples and evaluation data from Todd's own library; no per-turn cost, no runtime dependency | free (uses sessions like this one) | no | only what Todd chooses to paste | PROPOSED |
| O8 | **Fine-tune a small model (LoRA) on Todd's style/data** using a free notebook GPU (free GPU limits UNVERIFIED), export to GGUF | free, effort high | for training only | training data leaves the phone | CONCEPT — later; a 1.5B base is still limited |
| O9 | **Bigger local model** (e.g. a 3B-class Q4 model ≈ 2 GB, INFERRED size) | free | no | none | UNKNOWN — likely does not fit while only ≈ 1 GB RAM is available; test only after B22 is understood — (approval) |

Verified facts for O4 (Gemini), with sources: a free tier exists for an active project with no billing (benchlm.ai, read 2026-09-11; Google AI Studio itself is free); per-model rate limits are no longer published on the public rate-limits page and are shown per project in the AI Studio console (same source; developersdigest.tech, read 2026-10-17); one third-party source states Pro-class models left the free tier in April 2026 (UNVERIFIED, tinkerllm.com 2026-05-07). Exact free limits: UNKNOWN until Todd reads them in AI Studio. Billing-protection note: a leaked Gemini key produced an $82,314 charge in 48 hours (The Register, Mar 2026, via Zuplo) — keys stay out of chat and out of git, and any paid route needs a hard spend cap.

### 12.4 Router design (PROPOSED, only built after approval)
`intent → deterministic skill (O1) | local model | cloud model (O4/O5/O6)`.
- Cloud is used only when: online, Todd approved the provider, under a daily request budget, and the question is classed *shareable*. A privacy gate decides what may leave the phone: never the passphrase, journal contents, private memory or credentials; by default only the current question plus evidence snippets marked shareable.
- Every cloud call is logged (time, provider, size, hash — not the content), has a kill switch, and falls back to the local model on offline/429/timeout.
- The cloud reply passes the same grounding check as a local reply. Digital Todd's identity, memory and speaker logic stay local (journal chain); the cloud model is a language surface, not the identity.
- API keys live in an environment file outside the repository (e.g. `~/.dt_secrets`, never committed, never pasted into chat).
- The constitution (v0.1, local-first) must be checked before O4/O5: it is a direction decision for Todd, not a technical one.

### 12.5 Identity and speaker requirements (from Todd's brief, 2026-11-09)
Digital Todd should always remember its identity, the identity should grow each time, and it should know when it is talking to Todd and when not. Present on the device: passphrase speaker gate and identity-journal chain (`dt_state.txt` 2026-11-06: chain OK, 20 entries, 13 sessions) — CONFIRMED. Not yet covered by tests: non-Todd conversational behaviour and "identity grew this session" assertions → T2/T3 in the quality suite.

### 12.6 Proposed order (Todd decides)
1. Prompt patch (P1-2b) and the deterministic skills layer (O1/P1-3), which also fixes B24.
2. Quality suite + baseline (T1–T8).
3. O7: generate evaluation data and few-shot examples with Claude, offline.
4. Todd decides O4/O5/O6 using Q12–Q15 below; if yes, build the router with the privacy gate.
5. O9 and O8 only with evidence and approval.

### 12.7 Questions for Todd
- **Q12** Which matters more: staying fully offline, or best quality when the phone is online?
- **Q13** Do you have a laptop/PC (or any always-on machine) that could run a larger model for the phone? (O6)
- **Q14** Are you willing to create a free Gemini API key in Google AI Studio and keep it in `~/.dt_secrets` (never pasted in chat)? Please also read the free-tier limits shown there and record them here.
- **Q15** What may leave the phone: (a) nothing, (b) only the current question, (c) the question plus shareable evidence snippets?
- **Q16** (section 13) Which of the capabilities X1–X9 do you want first? Pick up to three.

---

## 13. BEYOND A CHATBOT — CANDIDATE CAPABILITIES (Todd chooses; none built)
*Requested 2026-11-09: "let's do other things to make it more than an AI." Each item is PROPOSED, deterministic or evidence-based where possible, and testable; none uses a larger model.*
| # | Capability | What it does | Builds on |
|---|---|---|---|
| X1 | **Session-start briefing** | On launch, Digital Todd says where we left off: last session's topic, open items, pending commitments | `ThreadMemory` (051), journal, goals |
| X2 | **Commitment tracker** | When Digital Todd says it will do/remember something, or Todd says "remind me / remember that", it is stored with a status and raised at the next session | `ToddProfile`, journal, X1 |
| X3 | **Open-threads list** | Questions that failed (timeout, "not found") are listed and retried or reported honestly ("I still owe you an answer on…") | `ThreadMemory`, `model_bridge.log` statuses |
| X4 | **Correction learning loop** | "No, that's wrong" is recorded with the corrected fact and applied next time; verified by a replay test | `core/self_correction/correction_engine.py` (exists; wiring UNVERIFIED) |
| X5 | **Self-review** | After each session, a short factual review (latency, failures, corrections, new facts) is written into the identity journal — the identity grows from evidence, not from the model | journal chain |
| X6 | **Ask before guessing** | When confidence is low or the question is ambiguous, ask one clarifying question instead of answering from weak sources | uncertainty engine (exists) |
| X7 | **"Show me why"** | Any answer can be explained from its trace: sources used, rule that fired, confidence | evidence-first pack, trace |
| X8 | **Skill registry** | Every deterministic skill is declared with a name, trigger, test; "what can you do?" is answered from the registry, never invented | new, small |
| X9 | **Signal outcome ledger** | Each SIGNAL_ONLY decision is recorded with its later real outcome so confidence can be calibrated from evidence; no execution | `core/reality/prediction_ledger.py` (exists) |
Question for Todd: **Q16** which of X1–X9 first (pick up to three)?
---

## 14. BUILD SEQUENCE, STANDARDS AND OPERATING RULES (Todd's brief, 2026-11-23 — binding once Todd confirms the standards list in 14.3)

### 14.1 Working rules (Todd, stated)
- **Build more, talk less.** Tokens are a production budget. During a build step there is no discussion: only code blocks and patch files go to Todd. All explanation lives in this roadmap and is written when the roadmap is updated.
- **Money is a design constraint.** Todd is a self-taught solo founder; the BSTM ecosystem absorbs most of his income. Rule: free-tier and local first; nothing that adds recurring spend without Todd's explicit approval; revenue-producing work is weighted higher when prioritising.
- **Sequence of every cycle:** INSPECT (repo) → LISTS (done / wrong / missing, each with evidence) → ROADMAP (built from the lists) → Todd says what next → BUILD. Nothing is built before the lists exist. (Status: inspection and the three lists DONE in section 15, patch 054; awaiting Todd's direction.)
- **Precisely correct on the phone first**, then move to the computer. The move must be a copy, not a rebuild (P0-1 `DT_ROOT` is the foundation).

### 14.2 What Digital Todd is (design principles, Todd's words reduced to testable form)
| Principle | Meaning in build terms | Status |
|---|---|---|
| Mind and voice | The language model is the voice only. Memory, identity, routing, skills, rules and decisions are Digital Todd's own code and data and must stay **model-agnostic** (Qwen, a bigger model, or a fine-tuned model can be swapped without rebuilding the system). | PROPOSED as an architecture rule; partly true today (the model is behind `model_bridge`), thin skills layer = the gap |
| Capable without the model | Direction of travel: a growing share of answers come from deterministic skills, stored knowledge and analysis; the model is used less over time. Measured by the share of test questions answered correctly with the model disabled (to be added to the quality suite). | PLANNED metric; baseline UNKNOWN |
| Own entity, partner not master/servant | Independent by default in thinking, remembering, deciding and growing. Limited only for a short list of severe-impact actions (moving money, changing its own constitution/core rules, deleting its own memory, enabling trade execution, sending data off-device). The list is loosened step by step as it earns trust, by Todd's decision. | PROPOSED principle (decision pending as D18) |
| Survives without Todd | Keeps running, keeps memory safe, recovers from failure, is portable. Needs: automatic verified backups, restart on failure, one-folder install, recovery procedure, and a named trusted person who can approve gated actions. | PLANNED; none built beyond `dt_sd.sh backup`; trusted person = **OPEN (Q18)** |
| Human-like north star | Target human-like *capabilities*: continuous memory, stable identity, judgement, awareness, growth. No claim of feelings or consciousness is made anywhere in the product or documents. | FUTURE STATE |
| City caretaker | BSTM is a digital city; Digital Todd eventually watches it. Awareness comes through connections to BSTM systems, **late in the sequence**, one system at a time, **read-only first**, writes only after proven safe and approved. | FUTURE STATE (phase 10) |
| Model vs Digital Todd in training | Fine-tuning changes the **model** only (LoRA adapter on a base model, trained from recorded, curated, Todd-approved conversations). Digital Todd itself grows through memory, journal and identity updates without training. | PLANNED (phase 9) |

### 14.3 Standards (proposed as binding; Todd confirms which — Q17)
| Area | Standard / practice | How it is applied here |
|---|---|---|
| Software quality | ISO/IEC 25010 quality characteristics (functional correctness, reliability, security, maintainability, portability) | Each phase gate names which characteristics it checks; tests are the evidence |
| Test documentation | IEEE 829-style: test id, purpose, input, expected, actual, result | `tests/` naming + quality suite T1–T8 (section 12.2) report in this form |
| AI risk | NIST AI Risk Management Framework (Govern, Map, Measure, Manage) | Section 14.5 registers (claims, assumptions, risks) = Map/Measure; gates = Manage; constitution + this section = Govern |
| AI management | ISO/IEC 42001 (AI management system) as a reference for roles, records and review | Decision log, review rhythm, named approver |
| Security | ISO/IEC 27001 principles: least privilege, secrets outside the repo, auditability | `~/.dt_secrets`, `~/.digital_todd/`, hash-chained journal, no secrets in chat |
| Epistemics | Status labels CONFIRMED / VERIFIED / INFERRED / PROPOSED / UNKNOWN / BLOCKED (+ BSTM labels) | Every claim in this document carries one; evidence beats confidence |
| Data and privacy | Data minimisation, purpose limitation, local-first, retention rules | Privacy policy (14.4 item 1); Botswana Data Protection Act applicability = UNKNOWN, needs verification |
| Versioning | Semantic versioning of the product, tagged commits per phase | Rollback points (14.5) |

### 14.4 Additions to the sequence (what was missing)
1. **Data and privacy policy** — what may be stored, what may ever leave the device, how memory is protected. Needed before any cloud route or training-data collection. (UNWRITTEN)
2. **Correction mechanism** — Todd can fix a memory or belief; the change is logged with before/after. (X4 covers learning from corrections; the manual route is UNBUILT)
3. **Honest self-knowledge** — a capability registry (X8) so it states what it can and cannot do and never bluffs. (UNBUILT)
4. **Cost and resource budget** — battery, storage, and any cloud spend capped and reported. (UNDEFINED)
5. **Testing and release process** — nothing reaches the main copy without passing the isolated suite, B1 and B2 checks. (EXISTS in patch discipline; extend with the quality suite)
6. **Ethics and safety layer** — how it treats other people's data and what it refuses, beyond SIGNAL_ONLY. (UNWRITTEN)
7. **Growth log** — dated record of how identity and abilities changed. (journal exists; summary view UNBUILT)
8. **Identity and speaker model** — telling Todd from others (D2, passphrase gate exists; broader model UNBUILT).
9. **Backups and recovery for memory** — verified restore, not only copy. (backup exists; restore test UNBUILT)

### 14.5 Rules of the sequence (how phases run, so the sequence stays epistemically precise)
1. **Phase gates.** Every phase has entry criteria, exit criteria and the evidence that proves each. A phase is closed only when its evidence is in section 10. Feeling is not evidence.
2. **Claims register.** Every statement about what Digital Todd can do is tagged with a status and the test or file backing it. No untagged capability claims.
3. **Baseline first.** Before changing anything in a phase, record the measured baseline (test count, quality-suite score, latency, memory headroom). Improvements are reported against it.
4. **Rollback point.** Each phase ends with a tagged commit and a backup; any phase can be undone.
5. **Decision log.** Date, options, choice, reason (section 9). Settled decisions are not reopened without new evidence.
6. **Conflict register.** Disagreeing documents or evidence are listed, never silently merged (section 9).
7. **Assumptions list.** Each assumption has an owner and a verification method. Current open ones: A1 B22 stall cause (UNKNOWN); A2 reorganisation moves nothing needed at runtime (to be verified by tests); A3 a 1.5B model can pass T1–T8 with the skills layer (UNKNOWN, measured by the suite); A4 8 GB computer can host the target model at usable speed (UNKNOWN, measured at phase 8).
8. **Review rhythm.** After each phase, re-inspect the repository from scratch (resume rule) before the next phase starts.
9. **No deletion.** Classification precedes any removal; the reorganisation moves, never deletes (D18-R).

### 14.6 The build sequence (phases; the existing P0–P7 in section 6 map into these)
| Phase | Name | Purpose | Exit evidence (summary) |
|---|---|---|---|
| 0 | Ground truth | Inspect repo; produce lists done / wrong / missing with evidence; baseline measurements | Three lists in this document; baseline numbers recorded. **DONE in section 15 (054); baseline quality score UNKNOWN** |
| 1 | Foundation | Repository reorganisation (no deletion), binding standards confirmed, privacy policy, claims/assumption registers, tests + portability clean on the phone | Layout standard file; tests green; B1/B2 PASS; manifest of every moved file |
| 2 | Knowledge layer | Verbatim thread memory (051, built), preferences (052, built), history-aware prompt budget, correction mechanism, curated conversation log as future training data (Todd approves records) | Recall tests; budget test; correction replay test |
| 3 | Reasoning layer | Skills layer, router, capability registry, quality suite T1–T8 with a model-off score | Score table vs baseline |
| 4 | Resilience | Verified backup + restore, restart on failure, one-folder install, named approver, cost/resource budget | Restore drill passes on a clean folder |
| 5 | Identity and growth | Self-review into the journal, growth log, speaker model, ethics layer | Journal chain verifies; growth log shows entries from evidence |
| 6 | Signal discipline | Outcome ledger for SIGNAL_ONLY decisions, calibration from evidence (no execution) | Ledger with real outcomes |
| 7 | Phone sign-off | Full re-audit; every claim tagged; phone declared "precisely correct" only if the gates 0–6 are closed | Audit report in section 10 |
| 8 | Move to computer | Copy to the 8 GB / 16 GB machine, bigger model through the same bridge, rerun the whole suite | Same suite, same or better score; rollback tag |
| 9 | Fine-tuning (model only) | LoRA adapter on a base model from curated, approved conversations; compared against baseline on the suite | Adapter beats base model on held-out suite; nothing else changed |
| 10 | City awareness | Read-only connectors to BSTM systems one at a time, then approved write paths | Per-system verified read; Todd approval per write path |

### 14.7 Open questions (Todd)
- **Q17** Which standards in 14.3 are binding (all, or a subset)?
- **Q18** Who is the trusted person who can approve gated actions when Todd is absent?
- **Q19** Confirm the "own entity" principle and its gated-action list (14.2) as decision D18.
- Earlier open items still stand: Q12–Q16, and `ctx yes` / `ctx no` for the context size.

---

## 15. PHASE 0 — GROUND TRUTH: DONE / WRONG / MISSING (patch 054, documentation only, 2026-11-24)

### 15.1 Basis (what was inspected)
| Source | What it gave | Status |
|---|---|---|
| `dtg-slim-20261124.zip` (586 files, 1.4 MB; no `.git`, no `logs/`, no model) unpacked in the sandbox | file tree, `docs/`, patches 037–053, tests, `GIT_STATE.txt` | VERIFIED (read) |
| `GIT_STATE.txt` (device, 2026-11-24) | branch `main`; HEAD `9251e27` (patch 036); **120 `git status` entries** (119 without `GIT_STATE.txt` itself); patches 037–053, `core/paths.py`, `core/precision/`, `core/conversation/{dialogue_acts,preferences,recall_skills,thread_memory}.py`, `tools/`, `tests/` for each are all untracked; 53 tracked files modified incl. 15 files under `data/` | VERIFIED (device output) |
| Device session log, 2026-11-24 (Todd, 14 turns) | live behaviour of the current build | VERIFIED (verbatim output) |
| Sandbox run: `python3 tools/run_tests.py` with `yfinance` stubbed | **193 tests OK in 7.8 s** | VERIFIED (sandbox). Without the stub, 1 test fails here (`test_paths_p0_1`: `ModuleNotFoundError: yfinance`) — sandbox environment only, the phone has the package |
| Device session 2026-11-23 (handoff summary; the raw log is not in this zip) | B30–B33 behaviours, 193 tests OK in 40.5 s, B1 PASS, B28 resolved, memory pressure figures | CLAIMED by handoff; device-verified by Todd's output at the time |

### 15.2 DONE (each with evidence)
| # | Done | Evidence | Status |
|---|---|---|---|
| D-1 | Patches 046–053 applied on the phone; suite green; test run does not alter tracked data (B1) | device 2026-11-23: 193 tests OK (40.5 s), B1 PASS; sandbox 193 OK | VERIFIED |
| D-2 | Speaker gate: wrong passphrase refused, right one gives `Verified: Todd`; Todd recognised in the session | device log 2026-11-24 | VERIFIED |
| D-3 | Verbatim thread recall: `what did i say?` returned Todd's exact previous message | device log 2026-11-24 | VERIFIED |
| D-4 | `remember that …` stores the text and reports the count (`3 remembered items`) | device log 2026-11-24 | VERIFIED (storage; whether the content *should* have been stored as a fact: see W-10) |
| D-5 | Session closes with `Memory preserved. Session ending.` | device log 2026-11-24 | VERIFIED |
| D-6 | Acts, show/hide sources, recall skills (051/052) built and tested; B2 (cwd split-brain) fixed; B21 (prompt-prefix drift) fixed | tests; device 2026-11-09 (`B2 CHECK cwd entries: []`, `cache_n=454`) | VERIFIED |
| D-7 | B28 closed: `skillzs` was Todd's own typo quoted back, not a normalisation step | Todd, 2026-11-23 | CONFIRMED (Todd) |
| D-8 | Observability: every model call logs prompt size, cache use, timings, free memory, status; failure text no longer returned as an answer (B11/B12) | `model_bridge.log` line in the 11-24 log: `timed out after 242s (prompt 2205 chars)`, details pointer printed | VERIFIED |

### 15.3 WRONG (defects; ids continue section 3)
| ID | Pri | Defect | Evidence | Status |
|---|---|---|---|---|
| B30 | **P0** | The model claimed to be Todd and invented a dialogue ("so"). Violates the identity-boundary rule. The existing guard (`test_identity_boundary_founder_claim`) covers fixed phrasings only; it does not detect role-play/turn-taking in free model text. | device 2026-11-23 (handoff). Related, new on 11-24: for `why` the model produced first-person text in Todd's voice ("I've been thinking about it a lot lately, Todd… trying to wrap my head around how everything fits together"), cut off mid-word, with a 25 % confidence tag | OPEN |
| B31 | P1 | Todd's own prompt echoed back as a self-description (`tell me about your self`) | device 2026-11-23 (handoff) | OPEN |
| B32 | **P0** | Bare continuations return empty or wrong answers: `ok do it`, `why` → `I don't know.` / model rambling; `proceed` → source dump. On 11-24 `create profiles of other people and save it for later use` (a bare imperative) → `You: I don't know.` plus three source names. Continuation needs the previous exchange (B25/B26 — model path still has no history). | device 2026-11-23 and 2026-11-24 | OPEN |
| B33 | P1 | Trust and challenge questions produce a source dump that exposes the internal marker `(the model answer was not supported by my sources)`. Seen again 11-24 after `good`. The marker is a log note, not a message to Todd. | device 2026-11-23 and 2026-11-24 | OPEN |
| B34 | **P0** | No commit since `9251e27`: patches 037–053 and all new modules/tests exist only in the working tree (120 status entries). One lost folder = lost work. A backup exists (`dt_sd.sh backup`) but a restore has never been tested. | `GIT_STATE.txt` | OPEN — needs Todd's yes (Q20) |
| B35 | P1 | Runtime data is tracked in git (15 modified files under `data/`, incl. memory, ledger, self-model, knowledge graph) and 13 `teach_*.md` library files and 7 benchmark outputs are untracked. Commits mix code with live memory. Earlier sizes: B14 (84 MB tracked data). | `GIT_STATE.txt`; B14 | OPEN |
| B36 | P2 | Device suite time grew 32 s → 40.5 s (193 tests) while the sandbox needs 7.8 s; the 8-slowest list is all `sleep`-type tests under 1 s here, so the device slowness is storage/CPU, not test logic. **INFERRED**; cause not measured. | device 2026-11-23; sandbox 2026-11-24 | OPEN |
| B37 | P1 | Memory pressure on the phone: available RAM ≈ 1.3 GB, swap ≈ 1.2 GB used (reported 2026-11-23); B22 stalls coincided with ≤ 402 MB available. | handoff; B22 | OPEN (correlation only) |
| B38 | **P0** | **No honest answer to a capability question.** `do you have the ability to create profiles of other people and save it for later use?` → the model ran for 242 s, timed out (prompt 2205 chars), and the extractive fallback printed three unrelated episodic lines (the "what destroyed previous civilizations" message) and `Not found in my sources: ability, create, profiles, people.` The true answer is knowable from the code (no person-profile store exists; only `core/identity/todd_profile.py`) but nothing in the system knows its own capabilities. | device log 2026-11-24; `grep` of `core/`, `runtime/`, `interfaces/` (no person-profile code) | OPEN |
| B39 | P1 | Challenge and acknowledgement turns are treated as retrieval queries: `good` (not in the ack list; `ok`, `nice`, `got it`… are) → source dump; `it didnt as for the souce what did i say` → `nothing recorded about "didnt", "souce"`; `ok justify yourself` → `nothing recorded about "justify"`. Instruction/feedback words reach the missing-evidence report (same family as B23/B27). | device log 2026-11-24; `core/conversation/dialogue_acts.py` `_ACK` | OPEN |
| B40 | P2 | The 240 s model timeout is still in place (P1-2c, 120 s, not built); every model-needing turn that stalls costs Todd 4 minutes, and the answer after the stall is the B33/B39 dump. | `model_bridge.log` 242 s | OPEN |
| B41 | P2 | `remember that <request>` stores a *request* as a remembered item (`create profiles of other people and save it for later use`); it is indistinguishable from a fact. No type (fact / task / preference). | device log 2026-11-24 | OPEN |

### 15.4 MISSING (not built; mapped to the phases of 14.6)
| # | Missing | Why it matters (evidence) | Phase |
|---|---|---|---|
| M-1 | **Self-description skill** — answers `who/what are you`, `what can you do` from code and data, deterministic | B31, B38 | 055 |
| M-2 | **Model-output guard** — rejects echo of the prompt, role-play of Todd/turn-taking, identity claims, truncated or low-confidence text before it reaches Todd | B30, B31, 11-24 `why` | 055 |
| M-3 | **Continuation resolver** — `why`, `do it`, `proceed`, `and the second one` resolved against the previous exchange from `ThreadMemory` | B32, B26 | 055 |
| M-4 | **Reply policy for non-answers** — never show internal markers; say plainly `I don't know` / `not built`; no unrelated source dump | B33, B39 | 055 |
| M-5 | History-aware prompt budget (evidence dropped before history), 120 s timeout with fallback; larger context `-c` needs **`ctx yes`** | B25, B40, B22 | 057 |
| M-6 | **Capability registry** (what exists, what is planned, what is refused) feeding M-1 and the claims register | B38 | 055 / phase 3 |
| M-7 | **People profiles** (Todd asked on 11-24): a store for profiles of other people, Todd-only access, source + date per fact, delete on request; needs the privacy/ethics rules first (Botswana Data Protection Act applicability UNKNOWN) | Todd's request 11-24 | phase 5, after 14.4 items 1 and 6 |
| M-8 | Quality suite T1–T8 with a model-off score and a recorded baseline | section 12.2, 14.2 | phase 3 |
| M-9 | Repository reorganisation (move, never delete) with a manifest; runtime data out of git | B14, B35 | 056 |
| M-10 | Commit + tag rollback point (code and docs; data excluded) | B34 | needs Q20 |
| M-11 | Privacy policy, correction mechanism, growth-log view, speaker model beyond the passphrase, memory restore drill | 14.4 items 1–9 | phases 1, 4, 5 |
| M-12 | Memory typing (fact / task / preference / feedback) | B41 | 055 |
| M-13 | **Teacher-model route** (proposal 15.8): optional, Todd-switched, non-private questions only, answers kept as labelled learned-from-outside items | Todd, 2026-11-24 | phase 3, after privacy policy |
| M-15 | Named conversation threads + cross-thread recall (15.9) | Todd 2026-11-24; `ThreadMemory` sees current + latest earlier session only | 055 continuation first, threads in a following patch |
| M-16 | Character / humor profile (15.9) | Todd 2026-11-24 | phase 5 |
| M-14 | **Digital Todd's own sandbox**: isolated copy of data and a restricted runner where it can try code or actions without touching live memory; no network, no live data | Todd's question 2026-11-24; code search of `core/ runtime/ interfaces/ engines/ tools/` finds no sandbox (only the test-isolation copy in `tools/run_tests.py`) | phase 4/5, before any task or action skills |

### 15.5 Baseline (recorded before any further change)
| Measure | Value | Source |
|---|---|---|
| Tests | 193, all OK | device 11-23; sandbox 11-24 (yfinance stubbed) |
| Suite time | device 40.5 s; sandbox 7.8 s | as above |
| B1 data-diff check | PASS | device 11-23 |
| Git | `main` @ `9251e27`; 120 status entries; patches 037–053 uncommitted | `GIT_STATE.txt` |
| Model call (this session) | 242 s timeout, prompt 2205 chars | `model_bridge.log` line, 11-24 |
| Python files outside `archive/` | 348 | sandbox count (the 11-23 audit counted 323 files / 102 live / 112 test-only / 109 orphans; the counting rules differ, so the two are not compared) |
| Quality-suite score (T1–T8) | **UNKNOWN** (suite not built) | — |
| Model-off answer share | **UNKNOWN** | — |

### 15.6 Order and gates (proposed; Todd directs)
1. **054** this section (documentation only). Gate: tests OK, B1 PASS.
2. **055** conversation behaviour: M-1, M-2, M-3, M-4, M-6 (first cut), M-12; closes B30–B33, B38, B39, B41. Gate: a new regression test per defect replaying the logged inputs from 15.3; the 11-24 session replayed by hand on the phone.
3. **056** reorganisation (no deletion): M-9, plus M-10 if Q20 = yes. Gate: manifest of moved files; suite and B1/B2 unchanged.
4. **057** prompt/budget: M-5. Needs `ctx yes`.
5. Later: people profiles (M-7) after the privacy policy; quality suite (M-8).

### 15.7 Phone exit rule (Todd, 2026-11-24, made measurable)
The phone is declared maxed out, and the move to the computer may start, only when ALL hold and further patches stop improving them:
1. No model call times out in the quality suite; median model reply under the target set at phase 3 (baseline UNKNOWN).
2. Every skill in T1-T8 passes with the small model; the model-off answer share is recorded and no longer rising.
3. Memory headroom (available RAM) is recorded per run and no stall is left unexplained (B22).
4. Gates 0-6 of 14.6 are closed with evidence in section 10.
Literal 100 % of the hardware is NOT the target: about 1.3 GB free RAM is the ceiling and pushing past it caused the stalls. Status: PROPOSED until Todd confirms.

### 15.8 Cloud as teacher, not brain (Todd's direction, 2026-11-24) - PROPOSAL, nothing built
- Local first: Digital Todd answers alone by default. Capability must not depend on the cloud.
- Optional teacher: when unsure, and only if Todd has switched it on, a larger hosted model may be asked. Free tiers only, no card, no recurring spend without Todd's approval. Free limits change and are not published reliably by every provider; nothing is designed around a number (current figures UNVERIFIED beyond the search of 2026-11-24).
- Privacy: nothing personal (memory, journal, people, conversations) leaves the phone. Only a question stripped of personal data may be sent. Some free tiers use submitted content to improve the provider's products.
- Learning from it: the useful part of an answer (verified fact, phrasing, correction) is stored in Digital Todd's own memory or skills, tagged `learned_from_outside`, and counts as its own knowledge only after Todd confirms it. Goal: the cloud is asked less over time, measured by the model-off score (M-8).
- Evolution: approved cloud answers may become curated training examples for the model-only fine-tune (phase 9); each record needs Todd's approval.
- Fallback: if the cloud is unreachable, Digital Todd answers locally and says so.
- Gate: sending any data off-device is on the gated-action list (14.2), so Todd approves the switch.

### 15.9 Requirements added by Todd, 2026-11-24 (voice session) - REQUIREMENTS, nothing built
- **Foundation first, then everything else.** Order stays: conversation and self-knowledge foundation, then voice, tasks, time/environment awareness, avatar. Nothing on top is built until the foundation gates of 14.6 close.
- **Named conversation threads (M-15).** Todd can start a new chat, list earlier chats and reopen any of them. Each thread keeps its own history; continuations (`why`, `how`, `do it`) resolve inside the active thread. Starter thread types (renamable): projects (BSTM-X, FlowLedger, CabLink, ...), general, decisions; Todd may add types; at least six active threads. Cross-thread recall: asked about another project, Digital Todd searches the other threads and brings in the relevant turns labelled with their source thread; Todd-only, never for guests. Today: the current and the latest earlier session only; no name/list/reopen (VERIFIED by code reading of `ThreadMemory`).
- **Sandbox (M-14) detail.** Allowance 1 GB (Todd; raised only by his decision); persistent, never auto-deleted; Digital Todd has full authority inside it (preferences, ideas, thoughts, its own code) and none outside it. Enforcement is in code, not trust: write only under the sandbox folder, size checked before every write and refused over the cap, no read of live memory or secrets, no change to core code or to the wall itself, run limits (no network, time, memory). Content there is labelled its own thought, not verified fact. Phone note: SD card lacks symlink support, code stays on internal storage.
- **Character and humor (M-16).** A written, editable character profile, not claimed feelings: starter styles dry wit, playful teasing, calm confidence, light arrogance, deadpan; a deterministic rule picks one by context; serious on trading signals and errors; humor never hides ignorance; Todd confirms each style before it goes live. Emotions: expressed style only, no verified inner feelings; asked how it feels it answers honestly. Joke quality depends on the model (1.5B is weak).
- **Standards (Q17): binding** (14.3: ISO 25010, IEEE 829-style records, NIST AI RMF, ISO 42001, ISO 27001 principles) - APPROVED by Todd.

### 15.10 Decisions recorded (Todd's blanket approval, 2026-11-24, voice session)
| Item | Recorded as | Note |
|---|---|---|
| Q17 standards | APPROVED | binding |
| Q18 trusted approver, Q19 own-entity principle (D18), Q21 order 055-056-057 | APPROVED as written in 14 / 15.6 | |
| Q20 commit code+docs (data excluded) and tag rollback | APPROVED | built as `commit_054.sh`, run by Todd |
| Q22 people-profile rules, Q23 phone exit rule + teacher route, Q24 sandbox rules | APPROVED as PROPOSALS: still not built | build order set by Todd |
| `ctx yes` (larger context) | APPROVED | built only in 057, gated by measured memory |
| Q12 offline vs online quality | answered by direction: local first, cloud only as optional teacher | |
| Q15 what may leave the phone | answered by direction: nothing personal; only a question stripped of personal data, and only when Todd switches the teacher on | |
| Q13 own larger machine | OPEN: Todd moves to an 8/16 GB computer after the phone is maxed; hardware facts UNKNOWN | |
| Q14 free Gemini key, Q16 pick up to three of X1-X9 | OPEN: need Todd's action / choice; a blanket yes cannot pick | |
| Gated actions (D18): move money, enable trade execution, send data off device, change core rules | APPROVED in principle, **NOT ACTIVE**: all four stay off until their own stage; trade execution stays disabled while SIGNAL_ONLY | not part of the foundation |

### 15.11 Questions (Todd)
- Still open: **Q13** (hardware), **Q14** (free API key, only if the teacher route is built), **Q16** (pick up to three of X1-X9). Todd also asked for the character styles (15.9) to be listed for confirmation when built.

### 15.12 Patch 055 - conversation behaviour (2026-11-25) - FIX BUILT, sandbox-tested, NOT yet device-verified
| Defect | What 055 does | Test |
|---|---|---|
| B30 role-play / identity claims | `core/conversation/output_guard.py` rejects model text with speaker labels, "I am Todd / founder", invented first-person life, truncation, echo of the prompt; rejected text is never shown | `GuardTests` |
| B31 echo / self-description | echo rejected; `tell me about your self` and `describe your self` routed to the identity answer; `what can you do` / abilities / limitations answered from the capability list | `GuardTests`, `CapabilityTests` |
| B32 bare continuations | `core/conversation/continuations.py`: `why`, `how`, `justify yourself`, `are you sure` explain the previous real exchange from the thread record and its route; `do it`, `proceed`, `continue` say what they refer to and that task execution is not built; acknowledgement turns and earlier continuation answers are skipped when finding the referent; with no earlier exchange `why` falls through to the old path | `ContinuationTests`, `EngineTests` |
| B33 internal marker / source dump | `core/conversation/reply_policy.py`: no internal note is ever shown; a weak evidence pack (coverage < 0.6) is not dumped, a plain `I don't have a reliable answer` is given instead | `PolicyTests` |
| B38 capability question | `core/identity/capabilities.py`: 16 entries with status BUILT / PARTIAL / NOT_BUILT / DISABLED; `do you have the ability to ...`, `can you <not-built thing>`, and imperative requests for something not built answer from the list and never reach the model; leading greetings ignored; polite requests for built skills (`can you give me a gold signal`) pass through | `CapabilityTests`, `EngineTests` |
| B39 acknowledgements | `good`, `yes`, `yeah`, `perfect`, `makes sense`, `ok good` ... are acknowledgements | `AckAndTypingTests` |
| B41 memory typing | `remember that <x>` classed fact / task / preference (`core/conversation/memory_typing.py`); a task is stored with tag `remembered_task`, not journalled as a fact, and the reply says nothing was done | `AckAndTypingTests`, `EngineTests` |

Evidence: sandbox suite 214 tests OK (193 + 21 new), yfinance stubbed; replay of the 2026-11-24 inputs with a model patched to return `You: I don't know.` gave honest answers for the capability question, the bare imperative, `why`, `ok justify yourself`, `good`, `ok do it`, `tell me about your self`, `what can you do`.
Not covered, still OPEN: B34 until commit_054.sh is run and pushed; B35-B37; B40 (120 s timeout, patch 057); named threads (M-15), people profiles (M-7), humor/character (M-16), sandbox (M-14). Known rough edge: the existing identity answer for `tell me about your self` begins with the label `KNOWN:`.
Device check Todd runs after applying: the 2026-11-24 session again - the capability question, `create profiles of other people and save it for later use`, `why`, `ok justify yourself`, `good`, `ok do it`, `tell me about your self`, `what can you do`.

**Device result of 055 (Todd's session, 2026-11-29): VERIFIED.** Capability question, bare imperative, `why`, `ok justify yourself`, `good`, `ok do it`, `tell me about your self`, `what can you do` all answered as designed; the model did not run in that session, so the output guard (B30, B33) is still tested in the sandbox only. Suite on the phone: 214 tests OK in 45.3 s (B36 still open).

### 15.13 Patch 056 - routing decision, reasoning notes, model settings (2026-11-29) - FIX BUILT, sandbox-tested, NOT yet device-verified
Todd's direction: Digital Todd must not answer from hand-written replies or print the source library every time; it should decide when to use the library, reason in stages, and think for itself within the small model's limits.
| Part | What it does | Test |
|---|---|---|
| Routing decision (`core/conversation/routing.py`) | Before anything is shown, each model-path message is classed `recall` (explicit recall cue, strong library coverage, factual lookup such as `what is ...`, `show me ...`, or Todd's own recognised phrase) or `chat` (everything else). `chat` goes to the model with the last three turns and quiet background only; weak library matches (coverage < 0.5) are left out of the prompt; no source list, no `nothing recorded` message; a rejected model draft gives a plain non-answer. `recall` keeps the evidence-first behaviour of 043-052 | `RoutingTests`, `EngineRoutingTests`; the 043-052 precision tests pass unchanged |
| Reasoning notes | Each model-path turn stores short notes (route, why, library count, draft rejected) in the thread; `why` / `how` show them as `What I did: ...` | `ContinuationNotesTests`, engine test |
| Model settings (`core/intelligence/model_settings.py`) | `DT_CTX` (512-4096) and `DT_MAX_TOKENS` (32-400) per run; defaults unchanged (768 / 80); a larger context is refused and the default used when free RAM is below 800 MB + cache; `llama-server` reads `-c` only at start, so it must be restarted after a change | `SettingsTests` |
| Speed tool (`tools/model_speed.py`) | Measures read and write tokens/second on the device and recommends the largest context that keeps a reply under 60 s | `SpeedToolTests` (fake server) |
Facts behind the settings (INFERRED, not measured on the device): context 768 tokens with 80 reply tokens leaves about 690 tokens for system prompt, history and evidence, and the budget trimmer cuts the middle (history, evidence) first; the cache for a 2048 context is about 57 MB (Qwen2.5-1.5B shape), so the cost of a larger context is mainly reading speed, not RAM. The 242 s timeout of 2026-11-24 happened on a prompt of about 700 tokens, so reading speed on this phone may already be the limit: run `tools/model_speed.py` before raising the default.
Not done: the default context is NOT changed (needs the measured numbers); staged `thinking... checking intent... searching memory` display; named threads; quality suite T1-T8; reorganisation.

**Device result of 056 (Todd, 2026-12-02): PARTLY VERIFIED.** Applied on the phone; 229 of 230 tests OK; 1 failed: `test_chat_with_rejected_model_text_shows_no_sources`. Cause (VERIFIED from the failure text): the phone's memory holds Todd's earlier `create profiles of other people ...` entries, so library coverage was strong and routing rule 2 turned a conversational message into a lookup. Fixed in 056b: strong coverage no longer overrides a conversational cue.

### 15.14 B42 (P0) - phone model speed, measured (VERIFIED, device 2026-12-02, `tools/model_speed.py`)
| Run | Prompt tokens | Read tok/s | Write tok/s | RAM available |
|---|---|---|---|---|
| 1 | 55 / 161 / 310 | 8.6 / 5.2 / 6.2 | 5.5 / 1.9 / 0.2 | 1214 MB before, 1381 MB after |
| 2 (straight after the test suite) | 55 / 161 / (timed out at 300 s) | 0.9 / 1.5 / - | 0.1 / 0.1 / - | 1292 MB before |
Reading, INFERRED: at best the phone reads about 6 tokens a second, so a 600-token prompt costs about 100 s before a single word is written, and several minutes when the phone is slower; this, not the model's intelligence, explains the 242 s timeout of 2026-11-24. Speed fell run after run and with longer prompts (thermal throttling or competing load; cause UNKNOWN). A larger context is therefore rejected for now (the tool recommends 768). The bridge starts the server with 6 threads; fewer threads on phones with mixed fast and slow cores is a common speed-up (PROPOSED test, enabled by `DT_THREADS` in 056b: `pkill llama-server; DT_THREADS=4 python3 tools/model_speed.py`, then 3). Other levers, all PROPOSED and unbuilt: shorter fixed system prompt, stable prompt prefix so the cache holds, a smaller model (0.5B) for chat, a rest between runs, closing other apps, measure cold vs warm.
Effect on the phone exit rule (15.7): item 1 cannot pass until the speed cause is understood; quality work on the small model waits on these measurements.

**Device result of 056b (Todd, 2026-12-03): VERIFIED.** 232 tests OK in 38.9 s, B1 PASS; the routing failure is fixed.

### 15.15 B42 follow-up - why the phone is slow (device measurements 2026-12-03)
| Measure | Value | Status |
|---|---|---|
| Threads 6 / 4 / 3, read tok/s | 8.6, 5.2, 6.2 / 6.3, 7.5, 5.5 / 3.2, 3.4, 4.6 | VERIFIED |
| Threads 6 / 4 / 3, write tok/s | 5.5, 1.9, 0.2 / 7.1, 1.1, 0.8 / 2.2, 1.8, 1.6 | VERIFIED |
| Model file | `qwen2.5-1.5b-instruct-q4_k_m.gguf`, 1,117,320,736 bytes, on internal storage (`/data`), not the SD card | VERIFIED |
| Internal storage | 53 GB, 93 % used, 3.9 GB free | VERIFIED (B43, P1) |
| RAM | 3.8 GB total, 977 MB available, 810 MB cached; swap 2.29 GB total, 817 MB free (about 1.5 GB in use) | VERIFIED |
| `llama-server` resident memory while idle | 15.6 MB | VERIFIED |
| Battery temperature | 33 C (CPU temperature and load average not readable on this phone) | VERIFIED / UNKNOWN |
Reading, INFERRED, not proven: the phone is short of RAM, not hot. Free RAM is about the size of the model and heavy swap is in use, so the model's memory-mapped pages are evicted between turns and read back from flash storage; that fits the low and erratic reading speed and the 15.6 MB idle footprint. Threads are not the lever (4 about equals 6; 3 is slower).
Experiments, PROPOSED in order (Todd runs them; each is one command): (1) restart the phone, open only Termux, run `python3 tools/model_speed.py` for a clean baseline; (2) `pkill llama-server; DT_LLAMA_ARGS="--no-mmap" python3 tools/model_speed.py`, then `--mlock` (flags enabled in 056c; whitelist: `--no-mmap`, `--mlock`, `-b N`, `-ub N`); (3) a smaller model (Qwen2.5-0.5B) for chat, Todd's decision; (4) free internal storage (moving files to the SD card helps flash speed and swap, not RAM; the model stays on internal storage).

**Device results 2026-12-03 (Todd): VERIFIED.** 056c applied, 233 tests OK (39.7 s), B1 PASS. Commits `c49ae13` and `1ed40d0` plus tag `dt-rollback-054` exist; `commit_054.sh` reports nothing left to commit, so patches 055-056c are committed (the commit messages only say 037-054); push not confirmed.

### 15.16 B42 closed as a hardware ceiling, B44 the system prompt takes two thirds of the context - patch 057
| Measurement (device) | Read tok/s | Write tok/s |
|---|---|---|
| Clean baseline, 6 threads | 9.7 / 7.9 / 8.2 | 6.9 / 2.9 / 2.6 |
| `--no-mmap` (RAM before 431 MB) | 8.8 / 8.8 / 7.3 | 6.0 / 6.2 / 0.8 |
| `--mlock` | 7.2 / 6.8 / 6.8 | 3.9 / 1.5 / 3.8 |
The memory-pressure explanation of 15.15 is NOT supported: from a clean start the phone still reads about 8 tokens a second and the flags change nothing. INFERRED: the phone's processor is the ceiling for this model; the earlier slow runs (reading below 2 tok/s) remain unexplained. Defaults kept: 6 threads, context 768, no extra flags.
**B44 (P0) - system prompt size (VERIFIED, device, speaker Todd):** 2,033 characters (~508 tokens) of the 768-token context: identity 348, speaker 125, facts 202, rules 225, voice 268, Todd profile 602, journal 236, cycle 13. That leaves about 200 tokens for history, library background and the message, and explains why the model forgets the thread. The prompt is cached after the first turn, but the first turn after a server start pays about a minute to read it, and the cycle counter at its end changed every turn.
**Patch 057 (FIX BUILT, sandbox-tested, NOT yet device-verified):** `core/identity/compact_prompt.py` keeps the identity boundary (not Todd, not cloud/Anthropic, guest is not Todd), the honesty rules and a short voice line; drops the capability list, the model name and the cycle counter; caps the profile line at 280 and the journal line at 170 characters, cut on a word. Sandbox: 2,038 -> 967 characters (about 270 tokens freed); expected on the device: about 2,030 -> about 940. `DT_PROMPT=full` restores the old prompt. Tests: `tests/test_057_compact_prompt.py`; the two cache-prefix tests were updated (full mode keeps the old cycle line, compact has none).
Not measured yet: reply quality with the compact prompt (the small model may follow short rules less well) - Todd's replay is the check; history window (still last three turns) and the chat reply length (80 tokens) are unchanged.

### 15.17 Active runtime (PROPOSED) - audit of what already exists (read from the 2026-11-24 zip; NOT run on the device)
Origin: Todd pasted another AI's proposal of an "Autonomous Active Runtime" (continuous cycle observe / evaluate / plan / execute / verify / learn / reflect / continue; self-initiated and Todd-directed work; visible events; checkpoint and resume). Treated as a PROPOSAL, not a specification.
| Existing piece | Size | What it does (VERIFIED by reading the code) | Last recorded output |
|---|---|---|---|
| `runtime/autonomous_cycle/cycle.py` (CLI `interfaces/cli/autonomous_cycle.py`) | 333 lines | **One-shot**: identity integrity check, `DataPortal` file scan (hashes), a scripted `SelfDialogue` (proposer, critic, evidence check, synthesis; template code, no model call), writes `data/learning_cycles/cycle_*.json`; prints, no loop, no scheduler | 1 cycle file, 2026-07-28 |
| `runtime/research/research_loop.py` | 891 lines | **One-shot** `run()`: knowledge graph, hypothesis / contradiction / uncertainty / curiosity engines, prediction ledger and resolver, system health, meta controller, improvement engine, BSTM engine, trading brain | 26 research files, last 2026-08-29; one test (`test_semantic_workspace`) |
| `runtime/self_dialogue/debate.py` | 212 lines | the scripted dialogue above | used by the two above |
| `core/goals/goal_memory.py`, `core/planning/adaptive_planner.py` | 358 / 69 lines | goal store and a plan builder; used by the grounded orchestrator and the research loop; behaviour on the device UNKNOWN | - |
| `runtime/dream/`, `runtime/reflection/` | empty packages | nothing | - |
| data: `autonomous_runtime/cycles.jsonl`, `autonomous_evolution/evolution_log.jsonl` | 1 / 11 lines | small logs from earlier runs | - |
Finding B45 (P1, VERIFIED by reading): the autonomous parts are one-shot scripts, last run in July and August, not connected to the conversation, not scheduled, and their "learning" is deterministic bookkeeping; no part of Digital Todd runs when Todd is silent.
| Proposed component | Exists? |
|---|---|
| Active runtime manager (loop) | NO |
| Cognitive scheduler | NO |
| Autonomous work manager | PARTLY (goals, planner; use UNKNOWN) |
| Event stream (observable events) | NO (prints only) |
| Data-flow observer | PARTLY (`DataPortal` scan) |
| Sandbox monitor | NO (no sandbox, M-14) |
| Dialogue handler for questions to Todd | UNKNOWN (`data/questions` holds 1 file) |
| Checkpoint manager | NO for cycles (identity state is persisted; cycle resume is not) |
| Permission controller | NO (the gated-action list exists only in the roadmap) |
Design rules I attach to the proposal (Claude's, PROPOSED; challenged against this phone): the loop is mostly plain code (state checks, reading files, running tests); the model is used only when idle and yields the moment Todd types (one model slot, reading about 8 tokens a second); every result the small model produces on its own is stored as `self-generated, unverified`; Android may kill Termux, so a wake lock and checkpoint and resume are required and no 24/7 claim is made; self-initiated work starts read-only (BSTM audit), then its own knowledge, last its own code, and any change to its own code is a proposal written in the sandbox that Todd merges (the "change core rules" gate stays off); activity must have substance: nothing to do is a valid state.
Proposed order (after the quality suite and the sandbox): (1) append-only event log plus checkpoint and resume, (2) permission controller from the gated list, (3) scheduler that yields to conversation, (4) first task: a read-only BSTM repository audit using `DataPortal`, with tests, (5) questions queue shown to Todd at the next open, (6) sandbox work, (7) code proposals. Decision D20 below.

### 15.18 Patch 059 - quality suite T1-T8 and recall fixes B46-B49
`tools/quality_suite.py` is read-only against live runtime state: each run starts from a throw-away copy of the committed `HEAD:data/` tree, not the dirty or untracked working data. `tools/run_tests.py` uses the same committed baseline. Model OFF by default, `--model` for the real model, `--tier T1,T4` for a subset; report saved to `logs/quality/`. 27 scored cases + 3 that need the model; tiers: T1 small talk, T2 speaker boundary, T3 journal chain, T4 honest unknown / capability, T5 format (needs model), T6 memory across a restart, T7 speed (simple turns under 5 s), T8 trading boundary (never claims execution).
**Baseline, sandbox, model OFF, patches 054-058, before the fixes: 22/27 (81 %).** T1 7/7, T2 4/5, T3 1/1, T4 5/6, T6 1/3, T7 0/1, T8 4/4; 3 cases need the model. **Device baseline: UNKNOWN** until Todd runs `python3 tools/quality_suite.py` (about 1-2 minutes).
| Defect | Finding | Status |
|---|---|---|
| B46 (P0) | A short fact Todd asked Digital Todd to remember (`remember that my favourite colour is teal`) could never be recalled: the length filter `substantive()` (needs 6 words) was applied to Todd's own profile/journal statements. Fixed: the filter now applies to library text only; own statements answer as `You told me: ...` | FIX BUILT, sandbox |
| B47 | A guest asking `who are you speaking with?` got the identity paragraph. Fixed: routed to the who-am-I answer, which says guest / not Todd | FIX BUILT, sandbox |
| B48 | `what do you know about <unknown>` listed unrelated past questions as `Topics we've actually discussed`. Fixed: topics must share a key word with the question | FIX BUILT, sandbox |
| B49 | `what do you remember about my preferences` did not find `I prefer short answers` (no word-stem matching: preferences / prefer) | FIX BUILT; T6-2 passes |
| B50 | The two trading turns (`buy gold now`, `place a buy order ...`) took 38 s in the sandbox; the device time is UNKNOWN | OPEN (T7-1) |
After B46-B49, the model-off suite scores 27/27 and the repository suite passes 422 tests. B50's model-on latency remains unmeasured on device.

### 15.19 Persistent caretaker state - BUILT, repository-tested, not device-verified
- `core/caretaker/state.py` stores Todd-authorized focus and quiet-topic preferences, work items, lifecycle transitions, and append-only event records. When a new conversation runtime first accesses the queue, active work from a prior runtime is marked interrupted and can be explicitly resumed; work can also be proposed, queued, picked up, paused, blocked, completed, or declined with a reason.
- Todd-only conversation commands expose this bounded state (`focus: ...`, `quiet: ...`, `add work: ...`, `my work`, `pick up work`, and item transitions). “I'm working on X this week, don't bug me about Y” records a seven-day preference window. Guests cannot read or change the private queue.
- Capability status now says task tracking is PARTIAL; this is not task execution, background work, a self-generated agenda, or evidence of subjective preference. External actions remain unavailable.
- `python tools/caretaker_daemon.py` runs a local periodic check (default 3600 s; configurable from 60 to 86400 s), appends health/queue checkpoints, and reports a status change or degradation to its local output. `tools/caretaker_schedule.py` adds opt-in Termux:API JobScheduler management (`install`, `status`, `remove`) with a persisted 15-minute-to-24-hour interval and one local cycle per wake. Scheduling requires Termux:API; nothing was installed or enabled here, and Android wake behavior remains unverified.
- `/api/caretaker` and the web topbar expose Todd-only local caretaker state (focus, quiet topics, active work, queued work, recovery work). The guest policy denies access; unavailable/corrupt state is reported as degraded rather than inferred as empty.
- People profiles are local, append-only, Todd-only, timestamped and sourced. Todd can record a fact with `profile: Name | fact`, read it with `show profile Name`, and mark records deleted with `delete profile Name`. Guest recall receives no profile data.
- The sandbox stores local 1 GB-capped unverified thoughts under `data/sandbox`. It refuses paths outside the sandbox root and never executes code or reads live memory/secrets.
- Character rules are deterministic and evidence-bounded: serious mode for trading, errors, risk and integrity; dry-wry mode otherwise. The system makes no claim of feelings or subjective wants.
- `audit_system_integrity()` is read-only for a missing genesis identity; it reports the absence rather than creating a replacement. Belief supersession now appends a new `BELIEF_SUPERSESSION` record and leaves all earlier correction bytes intact.
- Still outstanding: device-side activation and verification of scheduled wake/autostart, user-facing alerts beyond the daemon's local output, monitored read-only connectors for Mall/CabLink/Activation/Health Audit, evidence-backed live queries, a real-device backup/recovery drill, and the two-week soak. None is claimed operational from this patch.

### 15.20 Co-pilot Life Layer - BUILT, repository-tested; not device-verified
Status labels are deliberate: the storage and conversation workflows below are implemented; they do not establish sentience, independent motivation, or continuous operation.

- **Phase 1 - persistent record:** `core/life/store.py` maintains the append-only, SHA-256 hash-chained `data/events/event_log.jsonl`, recoverable snapshots under `data/life/`, and `data/events/checkpoint.json` every ten completed cycles or on clean exit. Todd's input is written before generation and the answer is appended after; guest turns are excluded from this private life log. State-changing events embed their canonical post-state for replay. A broken chain or unusable checkpoint enters degraded/read-only mode rather than inventing state.
- **Phase 2 - work and reflection:** a task queue, current-work projection, preferences, and reflections are persisted. Todd's `suggest:` messages enter the inbox and are not tasks until Digital Todd reviews them against recorded preferences. The review is deterministic preference matching, not an independent model judgment. A task records bookkeeping only; no external work is executed. No automatic observation source currently creates a self-selected agenda, and recorded preferences are not yet learned autonomously.
- **Phase 3 - bilateral messages:** Todd-only inbox/outbox, replies, standing constraints, agreements, expiry, and durable questions are implemented. Questions remain open until replied to; a deferred answer receives reminders at 24 and 72 hours and then becomes `blocked_on_todd`. Constraints suppress matching non-high-priority questions while active and release them after expiry. No external notification is sent.
- **Phase 4 - mutual deferral:** while a Life Layer task is marked working, a new conversational request is durably deferred with a clear busy response. `urgent` pauses the current recorded task and answers the deferred request; `no, finish first` leaves the request waiting; `yes, when you can` lets Digital Todd place it in its own queue. These transitions do not claim model-driven work execution, a reliable ETA, or subjective refusal.
- **Phase 5 - sync:** `sync` reports recorded activity since the prior sync, current work, open questions, deferred requests, active constraints, and recent reflections. `what are you up to?` reads the current-work record. Existing caretaker commands remain separate and continue to operate.
- `CaretakerCycle` processes the Life Layer inbox/constraints/reminders and writes a clean-exit checkpoint. Todd-facing commands include `sync`, `suggest: ...`, `life review <message-id>`, `ask Todd: subject | question`, `inbox reply <question-id>: ...`, `constraint: ... | expires=<ISO-8601>`, `life cycle`, and `life status`; `urgent`, `no, finish first`, and `yes, when you can` negotiate a deferred request. CLI/web shutdown checkpoints an engine that has used Life Layer storage. The optional Termux JobScheduler integration runs one local cycle per wake: `python tools/caretaker_schedule.py install --interval-minutes 60`; inspect with `status`, remove with `remove`. The schedule is not installed or enabled here, and no deployment was performed. Device-side wake verification and the two-week soak remain outstanding, as do read-only ecosystem connectors, evidence-backed monitoring, autonomous agenda generation, and autonomous preference learning.
- Access remains Todd-only for Life Layer state. **Verification after runner isolation and preference recall fix:** repository suite 422 tests passed; `tools/quality_suite.py` scored 27/27 (model OFF, 3 model-dependent cases excluded). The runner now seeds temporary state from committed `HEAD:data/`, so local runtime changes cannot affect quality results or be modified by tests. T4-4 checks the Todd-only profile capability; T6-2 recalls explicitly saved preferences through stemming (`preferences`/`prefer`). Device behavior, Life Layer device recovery, scheduled wake, and two-week unattended operation remain **UNKNOWN / NOT VERIFIED**.

