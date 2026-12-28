"""
Digital Todd Genesis v1.0

Adaptive Grounded Cognitive Orchestrator

Pipeline:

PERCEIVE
    ->
INTERPRET
    ->
WORKSPACE
    ->
RECALL
    ->
EVIDENCE
    ->
GROUNDING
    ->
REASON
    ->
REFLECT
    ->
RESPOND
    ->
LEARN
    ->
MONITOR
    ->
SELF-CORRECT
    ->
PERSIST

This layer introduces adaptive learning,
self-correction, metacognition, cognitive
ledger persistence, and trace persistence.
"""

from datetime import datetime, timezone

from core.cognitive_os.semantic_orchestrator import (
    SemanticCognitiveOrchestrator
)

from core.learning.adaptive_learning import (
    AdaptiveLearningEngine
)

from core.self_correction.correction_engine import (
    SelfCorrectionEngine
)

from core.metacognition.monitor import (
    MetacognitiveMonitor
)

from core.cognitive_ledger.ledger import (
    CognitiveLedger
)

from core.cognitive_ledger.entries import (
    CognitiveEntry
)


from core.knowledge_library.library_runtime import (
    KnowledgeLibraryRuntime
)
from core.paths import dt_path


def classify_evidence_level(source):
    mapping = {
        'explicit_user_statement': 'E3',
        'identity': 'E1',
        'user_input': 'E5',
        'internal': 'E5',
        'research_cycle': 'E7',
        'active_semantic_memory': 'E5',
    }
    return mapping.get(source, 'E5')

class AdaptiveGroundedOrchestrator(
    SemanticCognitiveOrchestrator
):

    def __init__(self):

        super().__init__()

        self.learning = (
            AdaptiveLearningEngine()
        )

        self.corrections = (
            SelfCorrectionEngine()
        )

        self.metacognition = (
            MetacognitiveMonitor()
        )

        self.ledger = (
            CognitiveLedger(
                storage_path=(
                    dt_path(
                        "data/cognitive_ledger/"
                        "runtime_ledger.jsonl"
                    )
                )
            )
        )

        self.last_entry_id = None
        self.ledger_read_errors = []
        self._restore_ledger_head()

        self.knowledge_library = (
            KnowledgeLibraryRuntime()
        )

        self._processed_contradictions = set()
        self._load_processed_contradictions()

    def _restore_ledger_head(self):
        """Continue the append-only entry chain after a process restart."""
        entries = self.ledger.all_entries()
        self.last_entry_id = entries[-1].entry_id if entries else None
        self.ledger_read_errors = list(
            getattr(self.ledger, "read_errors", [])
        )

    def _load_processed_contradictions(self):
        """Restore correction de-duplication across process restarts."""
        try:
            records = self.corrections.load_corrections()
        except OSError:
            return

        for record in records:
            original = record.get("original_belief")
            corrected = record.get("corrected_belief")
            if isinstance(original, str) and isinstance(corrected, str):
                self._processed_contradictions.add((original, corrected))

    def timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def synchronize_knowledge_library(
        self
    ):
        self.knowledge_library_warnings = {}
        try:
            return self.knowledge_library.synchronize()
        except (RuntimeError, OSError) as exc:
            self.knowledge_library_warnings = {
                "status": "degraded",
                "error": str(exc),
                "ingestor_errors": list(
                    getattr(self.knowledge_library.ingestor, "load_errors", [])
                ),
                "index_errors": list(
                    getattr(self.knowledge_library.index, "load_errors", [])
                ),
                "library_errors": list(
                    getattr(self.knowledge_library.index, "library_load_errors", [])
                ),
            }
            return dict(self.knowledge_library_warnings)

    def retrieve_library_knowledge(
        self,
        text,
        limit=5
    ):

        return (
            self.knowledge_library
            .retrieve_for_learning(
                query=text,
                limit=limit
            )
        )

    def attach_library_evidence(
        self,
        trace,
        library_results
    ):

        workspace = trace[
            "workspace"
        ]

        library_evidence = []

        for result in library_results:

            content = result.get(
                "content",
                ""
            )

            if not content:

                continue

            evidence = {

                "source":
                    "knowledge_library",

                "content":
                    content,

                "confidence":
                    min(
                        0.6,
                        max(
                            0.1,
                            result.get(
                                "retrieval_score",
                                0.1
                            )
                        )
                    ),

                "verified":
                    False,

                "provenance":
                    result.get(
                        "provenance",
                        {
                            "source_type":
                                "knowledge_library"
                        }
                    ),

                "document_id":
                    result.get(
                        "document_id"
                    ),

                "filename":
                    result.get(
                        "filename"
                    ),

                "chunk_id":
                    result.get(
                        "chunk_id"
                    ),

                "matched_concepts":
                    result.get(
                        "matched_concepts",
                        []
                    )
            }

            library_evidence.append(
                evidence
            )

        trace[
            "library_evidence"
        ] = library_evidence

        return trace

    def learn_adaptively(
        self,
        trace
    ):
        workspace = trace["workspace"]

        try:
            learning_record = self.learning.record_learning_cycle(
                cycle_id=trace["cycle_id"],
                concepts=workspace["concepts"],
                confidence=workspace["confidence"],
                uncertainty=workspace["uncertainty"],
            )

            for question in workspace["internal_questions"]:
                self.learning.add_unresolved_question(
                    question,
                    trace["cycle_id"],
                )

            return learning_record
        except (RuntimeError, OSError) as exc:
            if (
                isinstance(exc, RuntimeError)
                and not getattr(self.learning, "write_blocked", False)
            ):
                raise
            return {
                "write_blocked": bool(
                    getattr(self.learning, "write_blocked", False)
                ),
                "load_errors": (
                    list(getattr(self.learning, "load_errors", []))
                    or [str(exc)]
                ),
                "learning_cycles": self.learning.state.get(
                    "learning_cycles", 0
                ),
            }

    def populate_contradictions(self, trace):
        try:
            found = self.graph.detect_contradictions()
        except (RuntimeError, OSError) as exc:
            if (
                isinstance(exc, RuntimeError)
                and not getattr(self.graph, "write_blocked", False)
            ):
                raise
            found = []
            trace.setdefault("persistence_warnings", {})[
                "knowledge_graph"
            ] = (
                list(getattr(self.graph, "load_errors", [])) or [str(exc)]
            )

        trace["knowledge_graph_integrity"] = {
            "write_blocked": bool(
                getattr(self.graph, "write_blocked", False)
            ),
            "load_errors": list(
                getattr(self.graph, "load_errors", [])
            ),
        }

        bridged = []
        for item in found:
            first = item.get('first', {})
            second = item.get('second', {})

            older, newer = (
                (first, second)
                if first.get('timestamp', '')
                <= second.get('timestamp', '')
                else (second, first)
            )

            existing_belief = (
                f"{older.get('subject','')} "
                f"{older.get('predicate','')} "
                f"{older.get('value','')}"
            )
            incoming_belief = (
                f"{newer.get('subject','')} "
                f"{newer.get('predicate','')} "
                f"{newer.get('value','')}"
            )
            signature = (existing_belief, incoming_belief)
            if signature in self._processed_contradictions:
                continue
            self._processed_contradictions.add(signature)

            bridged.append({
                'existing': existing_belief,
                'incoming': incoming_belief,
                'existing_confidence': older.get('confidence', 0.0),
                'incoming_confidence': newer.get('confidence', 0.0),
                'evidence_level': classify_evidence_level(
                    newer.get('source', '')
                ),
            })

        trace['workspace']['contradictions'] = bridged
        return trace
    def detect_self_correction(
        self,
        trace
    ):

        workspace = (
            trace[
                "workspace"
            ]
        )

        corrections = []

        # A low-confidence conclusion
        # is not automatically a correction.
        #
        # A correction candidate is created
        # only when contradictory evidence exists.

        for contradiction in workspace[
            "contradictions"
        ]:

            correction = (
                self.corrections
                .record_correction(

                    cycle_id=trace[
                        "cycle_id"
                    ],

                    original_belief=
                        contradiction.get(
                            "existing",
                            "unknown"
                        ),

                    corrected_belief=
                        contradiction.get(
                            "incoming",
                            "unknown"
                        ),

                    reason=(
                        "Contradictory evidence "
                        "detected."
                    ),

                    old_confidence=
                        contradiction.get(
                            "existing_confidence",
                            0.0
                        ),

                    new_confidence=
                        contradiction.get(
                            "incoming_confidence",
                            0.0
                        ),

                    evidence_level=contradiction.get(
                        "evidence_level", "E5"
                    )
                )
            )

            corrections.append(
                correction
            )

        return corrections

    def cycle(
        self,
        text
    ):

        library_sync = (
            self.synchronize_knowledge_library()
        )

        library_results = (
            self.retrieve_library_knowledge(
                text
            )
        )

        trace = (
            super().cycle(
                text,
                persist_trace=False
            )
        )

        trace = (
            self.attach_library_evidence(
                trace,
                library_results
            )
        )

        trace[
            "knowledge_library_sync"
        ] = library_sync

        trace["knowledge_library_warnings"] = dict(
            getattr(self, "knowledge_library_warnings", {})
        )


        learning_record = (
            self.learn_adaptively(
                trace
            )
        )

        trace = self.populate_contradictions(trace)

        try:
            corrections = self.detect_self_correction(trace)
        except OSError as exc:
            corrections = []
            trace.setdefault("persistence_warnings", {})[
                "self_correction"
            ] = [str(exc)]

        monitoring = (
            self.metacognition.evaluate(

                workspace=
                    trace[
                        "workspace"
                    ],

                learning_statistics=
                    self.learning.statistics()
            )
        )

        trace[
            "adaptive_learning"
        ] = learning_record

        trace[
            "self_corrections"
        ] = corrections

        trace[
            "metacognition"
        ] = monitoring

        entry = CognitiveEntry(
            entry_type=(
                "cognitive_cycle"
            ),

            content=(
                trace[
                    "response"
                ]
            ),

            subject=(
                trace[
                    "input"
                ]
            ),

            confidence=(
                trace[
                    "workspace"
                ][
                    "confidence"
                ]
            ),

            evidence=[
                str(e)

                for e in trace[
                    "workspace"
                ][
                    "evidence"
                ]
            ],

            previous_entry_id=(
                self.last_entry_id
            ),

            metadata={

                "cycle_id":
                    trace[
                        "cycle_id"
                    ],

                "self_corrections":
                    len(
                        corrections
                    ),

                "unresolved_questions":
                    len(
                        trace[
                            "workspace"
                        ][
                            "internal_questions"
                        ]
                    )
            }
        )

        try:
            self.ledger.append(entry)
            self.last_entry_id = entry.entry_id
        except OSError as exc:
            trace.setdefault("persistence_warnings", {})[
                "cognitive_ledger"
            ] = [str(exc)]

        try:
            self.memory.save_trace(trace)
        except OSError as exc:
            trace.setdefault("persistence_warnings", {})[
                "cognitive_trace"
            ] = [str(exc)]

        return trace

    def heartbeat(self):

        heartbeat = (
            super().heartbeat()
        )

        heartbeat[
            "adaptive_learning"
        ] = (
            self.learning.statistics()
        )

        heartbeat[
            "self_correction"
        ] = (
            self.corrections.statistics()
        )

        heartbeat[
            "metacognition"
        ] = (
            self.metacognition.statistics()
        )

        heartbeat["persistence_warnings"] = dict(
            getattr(self, "persistence_warnings", {})
        )

        heartbeat["knowledge_library_warnings"] = dict(
            getattr(self, "knowledge_library_warnings", {})
        )

        heartbeat[
            "knowledge_library"
        ] = (
            self.knowledge_library
            .statistics()
        )

        heartbeat["knowledge_graph_integrity"] = {
            "write_blocked": bool(
                getattr(self.graph, "write_blocked", False)
            ),
            "load_errors": list(
                getattr(self.graph, "load_errors", [])
            ),
        }

        heartbeat["ledger_integrity"] = {
            "read_errors": list(self.ledger_read_errors),
            "last_entry_id": self.last_entry_id,
        }

        return heartbeat
