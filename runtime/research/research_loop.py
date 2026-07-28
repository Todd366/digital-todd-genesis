from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from core.knowledge_graph.graph import (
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

        self.predictions = (
            PredictionEngine()
        )

        self.beacon = GenesisBeacon()

        self.portal = DataPortal()

        self.cycle_dir = Path(
            "data/learning_cycles"
        )

        self.cycle_dir.mkdir(
            parents=True,
            exist_ok=True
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
        # HYPOTHESIS
        # ----------------------------------------

        print()
        print(
            "[3] HYPOTHESIS GENERATION"
        )

        hypothesis = self.hypotheses.create(

            (

                "A repository that continuously "
                "records observations, tests "
                "hypotheses and measures errors "
                "can improve its knowledge model "
                "over repeated cycles."

            ),

            evidence_ids=[
                node["id"]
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

            0.60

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


        return record
