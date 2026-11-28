from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from core.cognitive_ledger import (
    CognitiveEntry,
    CognitiveLedger,
)

from runtime.self_dialogue.debate import (
    SelfDialogue,
)

from runtime.research.research_loop import (
    ResearchLoop,
)
from core.paths import dt_path


class DigitalToddRuntime:
    """
    Digital Todd Genesis autonomous cognitive runtime.

    Execution pipeline:

        OBSERVE
          ↓
        LEARN
          ↓
        THINK
          ↓
        SELF-CRITIQUE
          ↓
        RESEARCH
          ↓
        SELF-DIALOGUE
          ↓
        CORRECT
          ↓
        REMEMBER
          ↓
        REFLECT
          ↓
        RECORD

    This is a transparent research prototype.
    It does not claim consciousness or independent agency.
    """

    def __init__(self):

        self.ledger = CognitiveLedger(
            dt_path("data/cognitive_ledger/runtime_ledger.jsonl")
        )

        self.hypothesis_file = Path(
            dt_path("data/hypotheses/hypotheses.jsonl")
        )

        self.reflection_file = Path(
            dt_path("data/self_reflections/reflections.jsonl")
        )

        self.correction_file = Path(
            dt_path("data/corrections/corrections.jsonl")
        )

        self.cycle_file = Path(
            dt_path("data/autonomous_runtime/cycles.jsonl")
        )

        for path in (
            self.hypothesis_file,
            self.reflection_file,
            self.correction_file,
            self.cycle_file,
        ):
            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

        # The important integration:
        # DigitalToddRuntime now owns the research engine.
        self.research = ResearchLoop()


    # ========================================================
    # LEARN
    # ========================================================

    def learn(
        self,
        content: str,
        source: str = "Todd",
    ):

        entry = CognitiveEntry(
            entry_type="observation",
            content=content,
            subject="Todd",
            source_type="human_input",
            source_reference=source,
            confidence=None,
            status="active",
        )

        self.ledger.append(entry)

        print()
        print("[LEARN]")
        print("Information received.")
        print()
        print("Memory ID:")
        print(entry.entry_id)

        return entry


    # ========================================================
    # THINK
    # ========================================================

    def think(
        self,
        content: str,
    ):

        print()
        print("[THINK]")
        print("I am examining the information.")
        print()
        print("Input:")
        print(content)

        hypothesis = {
            "type": "hypothesis",
            "content": content,
            "status": "unverified",
            "confidence": None,
            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),
        }

        with self.hypothesis_file.open(
            "a",
            encoding="utf-8",
        ) as f:

            f.write(
                json.dumps(
                    hypothesis,
                    ensure_ascii=False,
                )
                + "\n"
            )

        print()
        print("Hypothesis recorded.")
        print("Status: UNVERIFIED")

        return hypothesis


    # ========================================================
    # SELF CRITIQUE
    # ========================================================

    def self_critique(
        self,
        content: str,
    ):

        print()
        print("[SELF-CRITIQUE]")

        critique = {
            "subject": content,
            "questions": [
                "What evidence supports this?",
                "What evidence contradicts this?",
                "What assumptions am I making?",
                "What information is missing?",
                "Could another interpretation be possible?",
            ],
        }

        for question in critique["questions"]:

            print(
                "- " + question
            )

        return critique


    # ========================================================
    # CORRECT
    # ========================================================

    def correct(
        self,
        original: str,
        correction: str,
    ):

        record = {
            "original": original,
            "correction": correction,
            "source": "runtime",
            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),
        }

        with self.correction_file.open(
            "a",
            encoding="utf-8",
        ) as f:

            f.write(
                json.dumps(
                    record,
                    ensure_ascii=False,
                )
                + "\n"
            )

        print()
        print("[CORRECTION]")

        print(
            "Previous understanding:"
        )

        print(
            original
        )

        print()
        print(
            "Updated understanding:"
        )

        print(
            correction
        )

        return record


    # ========================================================
    # REFLECT
    # ========================================================

    def reflect(self):

        entries = self.ledger.all_entries()

        reflection = {
            "memory_count": len(entries),
            "observations": sum(
                1
                for e in entries
                if e.entry_type == "observation"
            ),
            "beliefs": sum(
                1
                for e in entries
                if e.entry_type == "belief"
            ),
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
        }

        with self.reflection_file.open(
            "a",
            encoding="utf-8",
        ) as f:

            f.write(
                json.dumps(
                    reflection,
                    ensure_ascii=False,
                )
                + "\n"
            )

        print()
        print("[REFLECT]")
        print("Current cognitive state:")
        print()

        for key, value in reflection.items():

            print(
                f"{key}: {value}"
            )

        return reflection


    # ========================================================
    # AUTONOMOUS THINKING PIPELINE
    # ========================================================

    def autonomous_think(
        self,
        content: str,
        run_research: bool = True,
    ) -> Dict[str, Any]:

        timestamp = datetime.now(
            timezone.utc
        ).isoformat()

        print()
        print("=" * 80)
        print("DIGITAL TODD — AUTONOMOUS THINKING PIPELINE")
        print("=" * 80)

        # ----------------------------------------------------
        # 1. LEARN
        # ----------------------------------------------------

        memory = self.learn(
            content,
            source="autonomous_runtime",
        )

        # ----------------------------------------------------
        # 2. THINK
        # ----------------------------------------------------

        hypothesis = self.think(
            content
        )

        # ----------------------------------------------------
        # 3. SELF-CRITIQUE
        # ----------------------------------------------------

        critique = self.self_critique(
            content
        )

        # ----------------------------------------------------
        # 4. RESEARCH
        # ----------------------------------------------------

        research_result: Optional[
            Dict[str, Any]
        ] = None

        if run_research:

            print()
            print("[RESEARCH]")

            try:

                research_result = (
                    self.research.run(
                        observation=content
                    )
                )

            except Exception as exc:

                print()
                print(
                    "[RESEARCH ERROR]",
                    type(exc).__name__,
                    str(exc),
                )

                research_result = {
                    "status": "error",
                    "error_type":
                        type(exc).__name__,
                    "error":
                        str(exc),
                }

        # ----------------------------------------------------
        # 5. SELF-DIALOGUE
        # ----------------------------------------------------

        print()
        print("[SELF-DIALOGUE]")

        dialogue = SelfDialogue()

        proposer = dialogue.proposer(
            content
        )

        critic = dialogue.critic(
            content
        )

        evidence_count = 0

        if research_result:

            if isinstance(
                research_result,
                dict,
            ):

                evidence_count = len(
                    research_result.get(
                        "evidence",
                        []
                    )
                )

        evidence = dialogue.evidence_check(
            evidence_count
        )

        synthesis = dialogue.synthesize(
            content,
            evidence_count,
        )

        dialogue_result = {
            "proposer": proposer.content,
            "critic": critic.content,
            "evidence": evidence.content,
            "synthesis": synthesis.content,
        }

        # ----------------------------------------------------
        # 6. CORRECTION
        # ----------------------------------------------------

        correction = self.correct(
            original=content,
            correction=(
                "The original hypothesis remains "
                "provisional until evidence and "
                "research results validate it."
            ),
        )

        # ----------------------------------------------------
        # 7. REFLECTION
        # ----------------------------------------------------

        reflection = self.reflect()

        # ----------------------------------------------------
        # 8. RECORD
        # ----------------------------------------------------

        result = {
            "timestamp": timestamp,
            "memory_id":
                getattr(
                    memory,
                    "entry_id",
                    None,
                ),
            "hypothesis": hypothesis,
            "critique": critique,
            "research": research_result,
            "self_dialogue": dialogue_result,
            "correction": correction,
            "reflection": reflection,
        }

        with self.cycle_file.open(
            "a",
            encoding="utf-8",
        ) as f:

            f.write(
                json.dumps(
                    result,
                    ensure_ascii=False,
                    default=str,
                )
                + "\n"
            )

        print()
        print("=" * 80)
        print("AUTONOMOUS THINKING PIPELINE COMPLETE")
        print("=" * 80)

        return result
