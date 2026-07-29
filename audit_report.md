# Digital Todd — Baseline Audit

**Commit:** `0608bad` (2026-07-29T01:09:52+02:00)
**Audit run:** 2026-07-28T23:16:40.021184+00:00

## Summary
- Total .py files: 213
- Syntax errors: 0
- Reachable from `run_digital_todd.py`: 12 modules
- Orphaned (non-test, unreached, unimported): 34
- Test files: 16
- Data files: 33 (tracked: 33, git-ignored: 0)

## Orchestrator Comparison
- `core/cognitive_os/orchestrator.py` — 669 lines — reachable from entry point: **False** — imported by: NOTHING
- `core/cognitive_os/adaptive_orchestrator.py` — 268 lines — reachable from entry point: **True** — imported by: ['run_digital_todd']
- `core/cognitive_os/grounded_orchestrator.py` — 1491 lines — reachable from entry point: **False** — imported by: NOTHING
- `core/cognitive_os/semantic_orchestrator.py` — 1119 lines — reachable from entry point: **True** — imported by: ['core.cognitive_os.adaptive_orchestrator']

## Orphaned Modules (candidates for review)
- audit_baseline.py
- core/absence/absence_engine.py
- core/capabilities/registry.py
- core/cognitive_ledger/audit.py
- core/cognitive_ledger/entries.py
- core/cognitive_ledger/ledger.py
- core/cognitive_ledger/relationships.py
- core/cognitive_ledger/versions.py
- core/cognitive_os/cycle.py
- core/cognitive_os/event_bus.py
- core/cognitive_os/events.py
- core/cognitive_os/grounded_orchestrator.py
- core/cognitive_os/health.py
- core/cognitive_os/orchestrator.py
- core/cognitive_os/state_machine.py
- core/cognitive_os/status.py
- core/cognitive_state/state.py
- core/cognitive_state/store.py
- core/cognitive_trace/trace.py
- core/epistemic/init.py
- core/epistemic/memory.py
- core/identity/init.py
- core/init.py
- core/metacognition/init.py
- core/provenance/init.py
- core/reality/error_engine.py
- core/reality_boundary/model.py
- core/self_model/model.py
- core/state/init.py
- core/world/init.py
- interfaces/cli/autonomous_cycle.py
- interfaces/cli/digital_todd.py
- interfaces/cli/research_mode.py
- runtime/digital_todd_runtime.py