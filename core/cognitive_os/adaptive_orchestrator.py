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

This layer introduces adaptive learning
without requiring a foundation model.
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

from core.cognitive_ledger.ledger import CognitiveLedger
from core.cognitive_ledger.entries import CognitiveEntry

from core.cognitive_ledger.ledger import CognitiveLedger
from core.cognitive_ledger.entries import CognitiveEntry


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
                storage_path="data/cognitive_ledger/runtime_ledger.jsonl"
            )
        )

        self.last_entry_id = None

        self.ledger = (
            CognitiveLedger(
                storage_path="data/cognitive_ledger/runtime_ledger.jsonl"
            )
        )

        self.last_entry_id = None

    def timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def learn_adaptively(
        self,
        trace
    ):

        workspace = (
            trace[
                "workspace"
            ]
        )

        learning_record = (
            self.learning
            .record_learning_cycle(

                cycle_id=trace[
                    "cycle_id"
                ],

                concepts=workspace[
                    "concepts"
                ],

                confidence=workspace[
                    "confidence"
                ],

                uncertainty=workspace[
                    "uncertainty"
                ]
            )
        )

        for question in workspace[
            "internal_questions"
        ]:

            self.learning.add_unresolved_question(

                question,

                trace[
                    "cycle_id"
                ]
            )

        return learning_record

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
        # It becomes a correction candidate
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

                    reason=
                        "Contradictory evidence detected.",

                    old_confidence=
                        contradiction.get(
                            "existing_confidence",
                            0.0
                        ),

                    new_confidence=
                        contradiction.get(
                            "incoming_confidence",
                            0.0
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

        trace = (
            super().cycle(
                text
            )
        )

        learning_record = (
            self.learn_adaptively(
                trace
            )
        )

        corrections = (
            self.detect_self_correction(
                trace
            )
        )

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
            entry_type="cognitive_cycle",
            content=trace["response"],
            subject=trace["input"],
            confidence=trace["workspace"]["confidence"],
            evidence=[str(e) for e in trace["workspace"]["evidence"]],
            previous_entry_id=self.last_entry_id,
            metadata={
                "cycle_id": trace["cycle_id"],
                "self_corrections": len(corrections),
                "unresolved_questions": len(
                    trace["workspace"]["internal_questions"]
                ),
            },
        )

        self.ledger.append(entry)

        self.last_entry_id = entry.entry_id

        self.memory.save_trace(
            trace
        )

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

        return heartbeat
