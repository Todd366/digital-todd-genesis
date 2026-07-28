from __future__ import annotations

import json
from pathlib import Path
from typing import List, Dict

from core.cognitive_ledger import CognitiveEntry, CognitiveLedger


class DigitalToddRuntime:
    """
    Digital Todd Genesis local cognitive runtime.

    Current loop:

        LEARN
          ↓
        THINK
          ↓
        SELF-CRITIQUE
          ↓
        CORRECT
          ↓
        REMEMBER
          ↓
        REFLECT

    This is a transparent research prototype.
    It does not claim consciousness.
    """


    def __init__(self):
        self.ledger = CognitiveLedger(
            "data/cognitive_ledger/runtime_ledger.jsonl"
        )

        self.hypothesis_file = Path(
            "data/hypotheses/hypotheses.jsonl"
        )

        self.reflection_file = Path(
            "data/self_reflections/reflections.jsonl"
        )

        self.correction_file = Path(
            "data/corrections/corrections.jsonl"
        )

        self.hypothesis_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.reflection_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.correction_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )


    def learn(self, content: str, source: str = "Todd"):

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


    def think(self, content: str):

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
        }

        with self.hypothesis_file.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(
                    hypothesis,
                    ensure_ascii=False
                )
                + "\n"
            )

        print()
        print("Hypothesis recorded.")
        print("Status: UNVERIFIED")

        return hypothesis


    def self_critique(self, content: str):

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
            print("- " + question)

        return critique


    def correct(self, original: str, correction: str):

        record = {
            "original": original,
            "correction": correction,
            "source": "Todd",
        }

        with self.correction_file.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(
                    record,
                    ensure_ascii=False
                )
                + "\n"
            )

        print()
        print("[CORRECTION]")
        print("Previous understanding:")
        print(original)

        print()
        print("Updated understanding:")
        print(correction)

        return record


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
        }

        with self.reflection_file.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(
                    reflection,
                    ensure_ascii=False
                )
                + "\n"
            )

        print()
        print("[REFLECT]")
        print("Current cognitive state:")
        print()

        for key, value in reflection.items():
            print(f"{key}: {value}")

        return reflection
