# Digital Todd — Live Runtime Integration Audit

Date: 2026-12-29
Branch reviewed: `main`

## Evidence boundary

This document records source-level wiring observed in the repository. It does not claim that every module has been exercised in a production session. Runtime claims remain subject to the isolated regression suite and real-device verification.

## Active conversation path

1. `runtime/conversation/engine.py` constructs `AdaptiveGroundedOrchestrator`.
2. `ConversationEngine.cognitive_response()` delegates a user message to the orchestrator's `cycle()`.
3. `core/cognitive_os/adaptive_orchestrator.py` calls the semantic base cycle with trace persistence deferred.
4. `core/cognitive_os/semantic_orchestrator.py` performs intent detection, workspace construction, reasoning, reflection, response synthesis, learning, state updates and episodic persistence.
5. The adaptive layer adds knowledge-library evidence, adaptive-learning updates, contradiction handling, self-correction and metacognitive evaluation.
6. The adaptive layer appends the cognitive ledger entry and persists the enriched trace.
7. The conversation engine persists provisional per-subject cognitive states, then continues through its broadcast, prompt/model and response-routing layers.

## Integration corrections

- The conversation engine now shares the orchestrator's existing `KnowledgeGraph` instance. It no longer creates a second in-memory graph snapshot against the same file.
- The semantic base cycle accepts `persist_trace`; the adaptive cycle defers that write and persists the enriched trace once.
- The adaptive orchestrator restores the last valid ledger entry ID at startup, preserving parent linkage across restarts.
- Previously recorded corrections are loaded into the contradiction de-duplication set, preventing the same correction from being re-recorded after every restart.
- Conversation memory recall searches ledger subjects, contexts and evidence as well as persistent episodic memory, with normalized token matching and surfaced read errors.
- The conversation engine now writes provisional `CognitiveState` records for extracted entities (or a concept fallback), linking each revision to the previous state and retaining evidence, unresolved questions and confidence. Generic prompts without a meaningful subject are not persisted as topic states.
- Storage integrity warnings are included in cycle traces and the adaptive heartbeat.
- Blocked or unavailable state, self-model, graph, learning, ledger, correction and episodic/trace persistence paths now have guarded degraded-operation handling where the live cycle can safely continue.

## Storage components covered by safeguards

- Cognitive ledger and cognitive-state JSONL readers: per-record UTF-8/JSON recovery with line-level diagnostics.
- Persistent memory: semantic JSON validation and JSONL recovery diagnostics.
- Cognitive state manager, knowledge graph and knowledge engine: unsafe-load write blocking; atomic replacement where supported.
- Adaptive learning state, persistent self-model and goal memory: schema checks and write blocking after unsafe loads.
- Self-correction history, prediction ledger, identity journal, thread memory, Todd profile and strategy memory: damaged-record diagnostics and valid-record recovery.
- Prediction and hypothesis engines: atomic history rewrites; updates/merges are blocked when source history contains unreadable records. Legacy hypothesis migration also uses atomic replacement.
- Entity registry and conversation preferences: invalid JSON/schema blocks persistent updates; normal writes use atomic replacement.
- Knowledge-library ingestion and index files: unsafe source/index loads block rebuilds and preserve both source and derived indexes; failed processed-file moves are retried without re-ingesting content.
- Document ingestion: duplicate files are moved to the processed directory; failed moves are retried on the next duplicate scan without re-ingesting content.
- Genesis identity and genesis-ID bridge: corrupt existing identity records do not silently generate a new lineage ID; a valid legacy ID can restore a damaged local ID file.
- Speaker authentication: corrupt credential state fails closed to Guest rather than being treated as an unenrolled account.
- Identity journal: append operations verify the existing hash chain before adding a new entry.

## Components not treated as active in the conversation cycle

These components exist in the repository but were not found to be part of the current `ConversationEngine.cognitive_response()` execution path during this audit:

- `CognitiveModuleCoordinator` is constructed by the conversation engine, but no active execute call was identified there. It was not force-connected because its execution path can invoke another orchestrator cycle and duplicate side effects.
- `CognitiveStateStore` is now an active append-only state-history layer, separate from `CognitiveStateManager`'s current-state JSON file.
- `KnowledgeEngine` and `MemoryEngine` are not used by the inspected live conversation cycle.
- `GoalMemory` belongs to the separate grounded orchestrator path.
- `PredictionEngine` and `HypothesisEngine` belong to the research/prediction path rather than the current conversation cycle.

These are integration observations, not deletion proposals. Do not connect them merely to increase apparent module coverage. First establish the intended data contract, ownership, and whether their work would duplicate an existing live component.

## Verification still required

- Complete the current GitHub Actions run after the latest storage and runtime changes. A prior combined run passed 329 regression tests; that result predates the newest knowledge-library and identity hardening.
- Exercise a full conversation cycle with healthy stores and confirm one enriched trace and one ledger entry per turn.
- Exercise a full conversation cycle with each persistence layer deliberately made read-only and verify that response generation continues with explicit integrity warnings.
- Verify on the intended Android/Termux environment; GitHub Actions is Linux/Python CI, not a device-level test.
- Do not infer production deployment or model-server availability from repository tests.
