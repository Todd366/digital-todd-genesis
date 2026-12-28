# Digital Todd Genesis — repository baseline and active work

**Audit date:** 2026-12-29  
**Repository:** `Todd366/digital-todd-genesis`  
**Baseline branch:** `main`  
**Baseline commit:** `96615c454c90bc5d40bf6ea79a8cd3161b747d73`  
**Working branch:** `work/digital-todd-hardening`

This record is additive. It does not supersede earlier roadmap entries, phone observations, or historical evidence. It records only what was inspected during this repository session.

## Evidence boundary

- **CONFIRMED:** GitHub repository metadata and file contents were retrieved.
- **IMPLEMENTED:** A repository change was committed to the working branch.
- **NOT YET TESTED:** No local Python execution environment or repository checkout was available in this session.
- **NOT VERIFIED:** A successful CI run, device run, model-backed conversation, or end-to-end operational result has not yet been observed.
- **OUTSTANDING:** The complete application audit and runtime integration work remain open.

## Baseline observations

1. The repository contains a Python application with CLI and web entry points, a large conversation engine, cognitive and memory subsystems, identity controls, autonomous research components, and a substantial test suite.
2. The repository includes `tools/run_tests.py`, which creates a temporary copy of `data/`, redirects runtime state, disables the live model server, and runs unittest discovery. This is the intended regression entry point; do not replace it with bare unittest discovery.
3. The current `requirements.txt` includes Android/Termux-local wheel URLs for NumPy and pandas. Those paths are not portable to GitHub-hosted Linux runners. CI must install cross-platform dependencies separately until dependency declarations are split safely.
4. The existing README labels the system as developed but not yet tested end-to-end. This session does not change that status.
5. The roadmap documents known gaps including modules not reachable from the live CLI, a large conversation-engine monolith, web authentication limitations, and unverified external persistence. Those findings must be re-audited against current code before any status is changed.

## Change made on the working branch

### CI validation workflow

**File added:** `.github/workflows/digital-todd-checks.yml`

The workflow adds two non-deployment checks:

- Python syntax compilation across repository Python files outside the historical `archive/` tree.
- The existing isolated regression runner, `python3 tools/run_tests.py`, on Python 3.12 with cross-platform test dependencies installed explicitly.

The workflow has read-only repository permissions and does not deploy, publish, modify application data, or alter runtime integrations.

**Status:** IMPLEMENTED in GitHub working branch.  
**Test status:** NOT YET TESTED in a completed Actions run.  
**Verification required:** Inspect the Actions run and its job logs; fix any failures before treating the workflow as operational.

## Work still required

### P0 — safety and reproducibility
- Run the isolated test suite and confirm the live tracked data remains unchanged.
- Validate test isolation for every persistent store, not only `data/`.
- Confirm the CI dependency set covers all imports without relying on Android-local wheel paths.
- Check Python-version compatibility against the Termux deployment environment.

### P1 — application execution
- Trace CLI startup through authentication, conversation routing, memory, response synthesis, and persistence.
- Trace web startup and every route through authentication and error handling.
- Exercise guest/Todd identity separation across all entry points.
- Verify model unavailable, slow, malformed, and empty-response paths.
- Verify session persistence and recovery with interrupted and malformed JSONL records.

### P2 — capability integration
- Build a current reachability map from each supported entry point.
- For each cognitive, epistemic, curiosity, hypothesis, prediction, research, goal, and correction module, record separately whether it is implemented, tested, reachable, and operationally verified.
- Integrate only where the existing architecture and evidence justify it; do not wire modules merely to increase apparent reachability.
- Preserve existing routes, APIs, schemas, data, and integrations.

### P3 — user-facing quality
- Audit the web UI at narrow and wide viewport sizes.
- Verify keyboard navigation, semantic labels, focus behavior, contrast, and screen-reader naming.
- Verify loading, empty, timeout, and error states.
- Measure latency and resource use on the actual target device before changing model/runtime defaults.

## Completion rule

A capability is not complete merely because its source file exists or a unit test passes.

Use four separate statuses:

| Status | Meaning |
|---|---|
| IMPLEMENTED | Code exists in the repository. |
| TESTED | A reproducible test exercised the behavior. |
| VERIFIED | The behavior was observed in its intended runtime/environment. |
| OUTSTANDING | Evidence or implementation is still missing. |

No deployment is part of this work. No historical status should be upgraded without new evidence.


## Additive web request hardening

**Files changed:** `interfaces/web/server.py`, `tests/test_web_server_validation.py`

The existing `POST /api/chat` route now rejects missing, malformed, or negative Content-Length values; rejects request bodies above 64 KiB before reading them; and accepts only a JSON object containing a non-empty string `message`. The route and conversation-engine integration remain in place.

Regression coverage was added for valid trimming, malformed JSON, invalid UTF-8, non-object JSON, non-string/blank messages, negative lengths, and oversized bodies.

**Status:** IMPLEMENTED; test cases added.  
**Test status:** The CI syntax job passed for the immediately preceding workflow revision (363/363 Python files compiled). The regression job was cancelled by a newer branch update before completion. The latest application-code revision still requires a completed regression run.

The web server also uses a shared `ConversationEngine` behind `ThreadingHTTPServer`. Requests are now serialized around `engine.answer()` so simultaneous requests cannot interleave mutable conversation state. A concurrency regression test was added to assert only one turn enters the shared engine at a time.
