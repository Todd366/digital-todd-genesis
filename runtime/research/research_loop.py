from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from core.knowledge.graph.knowledge_graph import (
    KnowledgeGraph
)

from core.cognition.hypothesis_engine import (
    HypothesisEngine
)

from core.cognition.contradiction_engine import (
    ContradictionEngine
)

from core.cognition.uncertainty_engine import (
    UncertaintyEngine
)

from core.cognition.curiosity_engine import (
    CuriosityEngine
)

from core.reality.prediction_engine import (
    PredictionEngine
)

from core.lineage.genesis_beacon import (
    GenesisBeacon
)

from runtime.portal.data_portal import (
    DataPortal
)

from core.cognition.hypothesis_evolution import HypothesisEvolution

from core.reality.prediction_ledger import PredictionLedger
from core.reality.confidence_calibrator import ConfidenceCalibrator
from core.reality.prediction_resolver import PredictionResolver
from core.reality.prediction_evaluator import PredictionEvaluator
from core.reality.system_health import SystemHealth
from core.reality.health_history import HealthHistory
from core.reality.meta_controller import MetaController
from core.cognition.knowledge_assimilator import KnowledgeAssimilator
from engines.bstm_x.bstm_engine import BSTMEngine
from core.decision.trading_brain import TradingBrain
from core.conversation.dialogue_memory import DialogueMemory
from core.decision.decision_registry import DecisionRegistry
from core.reality.improvement_engine import ImprovementEngine
from core.cognition.strategy_memory import StrategyMemory
from core.planning.adaptive_planner import AdaptivePlanner
from core.paths import dt_path


class ResearchLoop:

    def __init__(self):

        self.graph = KnowledgeGraph()

        self.hypotheses = HypothesisEngine()

        self.contradictions = (
            ContradictionEngine()
        )

        self.uncertainty = (
            UncertaintyEngine()
        )

        self.curiosity = (
            CuriosityEngine()
        )

        self.prediction_ledger = PredictionLedger()

        self.evolution = HypothesisEvolution()

        self.calibrator = ConfidenceCalibrator(
            self.prediction_ledger
        )


        self.predictions = (
            PredictionEngine()
        )

        self.resolver = PredictionResolver(
            self.predictions,
            self.hypotheses,
            self.prediction_ledger
        )

        self.resolver.evolution = self.evolution

        self.evaluator = PredictionEvaluator()

        self.health = SystemHealth(
            self.graph,
            self.hypotheses,
            self.predictions,
            self.prediction_ledger,
            self.evolution
        )

        self.health_history = HealthHistory()

        self.meta_controller = MetaController(
            self.health_history
        )

        self.bstm_engine = BSTMEngine()

        self.trading_brain = TradingBrain(
            self.bstm_engine
        )

        self.decision_registry = DecisionRegistry()

        self.conversation_memory = DialogueMemory()

        self.knowledge_assimilator = (
            KnowledgeAssimilator(
                self.graph,
                self.conversation_memory
            )
        )

        self.planner = AdaptivePlanner(
            self.meta_controller
        )

        self.strategy_memory = StrategyMemory()

        self.improvement_engine = (
            ImprovementEngine()
        )

        self.beacon = GenesisBeacon()

        self.portal = DataPortal()

        self.cycle_dir = Path(
            dt_path("data/learning_cycles")
        )

        self.cycle_dir.mkdir(
            parents=True,
            exist_ok=True
        )


    def evaluate_prediction(
        self,
        prediction_id,
        evidence
    ):

        return self.resolver.evaluate_and_resolve(
            prediction_id,
            evidence,
            self.evaluator
        )



    def system_status(self):

        return self.health.snapshot()





    def trading_analysis(
        self,
        symbol="GC=F",
        human_signal=None
    ):

        return self.trading_brain.evaluate(
            symbol,
            human_signal
        )


    def market_intelligence(self):

        return self.bstm_engine.analyse()



    def improvement_priority(self):

        return self.meta_controller.analyse()



    def improvement_plan(self):

        plan = (
            self.planner.create_plan()
        )

        self.strategy_memory.record(
            plan
        )

        return (
            self.improvement_engine.analyse(
                self.system_status(),
                plan
            )
        )



    def run(
        self,
        observation=None
    ):

        print()
        print(
            "============================================================"
        )

        print(
            "DIGITAL TODD GENESIS v0.3"
        )

        print(
            "AUTONOMOUS RESEARCH CYCLE"
        )

        print(
            "============================================================"
        )


        # ----------------------------------------
        # IDENTITY
        # ----------------------------------------

        print()
        print(
            "[IDENTITY]"
        )

        beacon = self.beacon.create()

        print(
            "Canonical:",
            beacon[
                "canonical_identity"
            ]
        )

        print(
            "Genesis:",
            beacon[
                "genesis_id"
            ]
        )

        print(
            "Instance:",
            beacon[
                "instance_id"
            ]
        )

        print(
            "Fingerprint:",
            beacon[
                "identity_fingerprint"
            ]
        )


        # ----------------------------------------
        # OBSERVE
        # ----------------------------------------

        print()
        print(
            "[1] OBSERVATION"
        )

        files = self.portal.scan()

        print(
            "Repository files discovered:",
            len(files)
        )


        if observation is None:

            observation = (

                "The Digital Todd Genesis "
                "repository currently contains "
                f"{len(files)} discoverable files."

            )


        print(
            "Observation:",
            observation
        )


        # ----------------------------------------
        # KNOWLEDGE GRAPH
        # ----------------------------------------

        print()
        print(
            "[2] KNOWLEDGE GRAPH"
        )

        node = self.graph.add_node(

            "observation",

            observation,

            {

                "source":
                    "autonomous_repository_scan",

                "file_count":
                    len(files)

            }

        )

        print(
            "Observation node:",
            node["id"]
        )


        # ----------------------------------------
        # ACTIVE SEMANTIC MEMORY
        # ----------------------------------------

        # Retrieve semantic context connected to
        # the current observation node.
        prior_context = (
            self.graph.find_related_context(
                node["id"],
                max_depth=3,
                direction="both"
            )
        )

        print(
            "Prior semantic context:",
            len(
                prior_context
            )
        )

        for context_item in prior_context:

            subject = context_item[
                "subject"
            ]

            object_ = context_item[
                "object"
            ]

            print(
                "  Context:",
                (
                    f"{subject['type']}: "
                    f"{subject['name']}"
                ),
                "--",
                context_item[
                    "relation"
                ],
                "-->",
                (
                    f"{object_['type']}: "
                    f"{object_['name']}"
                )
            )


        # ----------------------------------------
        # HYPOTHESIS
        # ----------------------------------------

        print()
        print(
            "[3] HYPOTHESIS GENERATION"
        )

        # ----------------------------------------
        # SEMANTIC MEMORY EVIDENCE
        # ----------------------------------------

        # Reuse canonical graph nodes as evidence.
        # Do not duplicate prior reasoning into new nodes.

        prior_evidence_ids = []

        for context_item in prior_context:

            subject = context_item[
                "subject"
            ]

            object_ = context_item[
                "object"
            ]

            if subject:

                prior_evidence_ids.append(
                    subject["id"]
                )

            if object_:

                prior_evidence_ids.append(
                    object_["id"]
                )


        # Remove duplicate evidence IDs
        # while preserving traversal order.

        prior_evidence_ids = list(
            dict.fromkeys(
                prior_evidence_ids
            )
        )


        # ----------------------------------------
        # HYPOTHESIS
        # ----------------------------------------

        hypothesis_statement = (
            "A repository that continuously "
            "records observations, tests "
            "hypotheses and measures errors "
            "can improve its knowledge model "
            "over repeated cycles."
        )


        # ----------------------------------------
        # HYPOTHESIS MEMORY REUSE
        # ----------------------------------------

        existing_hypothesis = (
            self.hypotheses.find_similar(
                hypothesis_statement
            )
        )


        if existing_hypothesis:

            hypothesis = (
                self.hypotheses.reinforce(
                    existing_hypothesis["id"],
                    evidence_strength=0.05,
                    reason=(
                        "new supporting semantic evidence"
                    )
                )
            )

            hypothesis["evidence_ids"].extend(
                [
                    node["id"],
                    *prior_evidence_ids
                ]
            )

        else:

            hypothesis = self.hypotheses.create(

                hypothesis_statement,

                evidence_ids=[
                    node["id"],
                    *prior_evidence_ids
                ],

                confidence=0.65

            )

        print(
            "Hypothesis:",
            hypothesis["statement"]
        )

        print(
            "Confidence:",
            hypothesis["confidence"]
        )


        # ----------------------------------------
        # CRITIQUE
        # ----------------------------------------

        print()
        print(
            "[4] INTERNAL CRITIQUE"
        )

        print(
            "Challenge:"
        )

        print(
            "- Does recorded information "
            "actually improve future behaviour?"
        )

        print(
            "- Can the system distinguish "
            "new evidence from duplicate data?"
        )

        print(
            "- Can predictions be measured "
            "against real outcomes?"
        )

        print(
            "- Could the system reinforce "
            "its own incorrect assumptions?"
        )


        # ----------------------------------------
        # UNCERTAINTY
        # ----------------------------------------

        print()
        print(
            "[5] UNCERTAINTY"
        )

        uncertainty = self.uncertainty.register(

            "Autonomous learning",

            (

                "Does repeated autonomous "
                "processing produce measurable "
                "improvement over time?"

            ),

            "high"

        )

        print(
            "Open question:",
            uncertainty["question"]
        )


        # ----------------------------------------
        # PREDICTION
        # ----------------------------------------

        print()
        print(
            "[6] PREDICTION"
        )

        prediction = self.predictions.create(

            hypothesis["id"],

            (

                "After multiple learning cycles, "
                "the system should accumulate "
                "more structured knowledge and "
                "reduce repeated uncertainty."

            ),

            self.calibrator.adjust(
                0.60
            ).adjusted_confidence

        )

        # ----------------------------------------
        # PREDICTION FEEDBACK HOOK
        # ----------------------------------------

        # Predictions start pending.
        # Future evaluation cycles can resolve them
        # and feed results back into hypotheses.

        prediction["hypothesis_id"] = (
            hypothesis["id"]
        )



        # ----------------------------------------
        # SEMANTIC RESEARCH GRAPH
        # ----------------------------------------

        # Persist the hypothesis as an explicit semantic node.
        hypothesis_node = self.graph.add_node(
            "hypothesis",
            hypothesis["statement"],
            {
                "hypothesis_id":
                    hypothesis["id"],
                "confidence":
                    hypothesis["confidence"]
            },
            confidence=hypothesis["confidence"],
            source="research_cycle"
        )

        # Persist the prediction as an explicit semantic node.
        prediction_node = self.graph.add_node(
            "prediction",
            prediction["prediction"],
            {
                "hypothesis_id":
                    hypothesis["id"],
                "confidence":
                    prediction["confidence"]
            },
            confidence=prediction["confidence"],
            source="research_cycle"
        )

        # Observation supports hypothesis.
        self.graph.add_relationship(
            node["id"],
            "supports",
            hypothesis_node["id"],
            confidence=hypothesis["confidence"],
            source="research_cycle"
        )

        # Hypothesis generates prediction.
        self.graph.add_relationship(
            hypothesis_node["id"],
            "generates",
            prediction_node["id"],
            confidence=prediction["confidence"],
            source="research_cycle"
        )


        print(
            "Prediction:",
            prediction["prediction"]
        )

        print(
            "Confidence:",
            prediction["confidence"]
        )


        # ----------------------------------------
        # CURIOSITY
        # ----------------------------------------

        print()
        print(
            "[7] CURIOSITY"
        )

        question = self.curiosity.generate(

            "Autonomous learning",

            (

                "Which learning cycle produced "
                "the greatest measurable improvement "
                "in prediction accuracy?"

            ),

            (

                "Prediction accuracy is currently "
                "not yet measured across cycles."

            ),

            "high"

        )

        print(
            "New question:",
            question["question"]
        )


        # Persist the uncertainty as an explicit semantic node.
        uncertainty_node = self.graph.add_node(
            "uncertainty",
            uncertainty["question"],
            {
                "domain":
                    "Autonomous learning",
                "priority":
                    "high"
            },
            confidence=0.5,
            source="research_cycle"
        )

        # Persist the curiosity question as an explicit semantic node.
        question_node = self.graph.add_node(
            "curiosity_question",
            question["question"],
            {
                "domain":
                    "Autonomous learning",
                "priority":
                    "high"
            },
            confidence=0.5,
            source="research_cycle"
        )

        # Autonomous learning has an uncertainty.
        self.graph.add_relationship(
            "Autonomous learning",
            "has_uncertainty",
            uncertainty_node["id"],
            confidence=0.5,
            source="research_cycle"
        )

        # Autonomous learning generates a curiosity question.
        self.graph.add_relationship(
            "Autonomous learning",
            "generates_question",
            question_node["id"],
            confidence=0.5,
            source="research_cycle"
        )


        # ----------------------------------------
        # CYCLE RECORD
        # ----------------------------------------

        record = {

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "observation":
                observation,

            "knowledge_node":
                node,

            "hypothesis":
                hypothesis,

            "uncertainty":
                uncertainty,

            "prediction":
                prediction,

            "prediction_id":
                prediction["id"],

            "hypothesis_id":
                hypothesis["id"],

            "question":
                question,

            "genesis_beacon":
                beacon

        }


        output = (

            self.cycle_dir

            /

            (

                "research_"

                +

                datetime.now(
                    timezone.utc
                ).strftime(
                    "%Y%m%d_%H%M%S_%f"
                )

                +

                ".json"

            )

        )


        with output.open(
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(

                record,

                f,

                indent=2,

                ensure_ascii=False

            )


        print()
        print(
            "============================================================"
        )

        print(
            "RESEARCH CYCLE COMPLETE"
        )

        print(
            "Cycle record:",
            output
        )

        print(
            "============================================================"
        )


        health_snapshot = self.system_status()

        self.health_history.record(
            health_snapshot
        )

        record["system_health"] = (
            health_snapshot
        )


        return record
