"""
Digital Todd Cognitive Workspace

Represents the temporary internal workspace
of one cognitive cycle.

The workspace contains:

attention
current input
active entities
concepts
memories
evidence
hypotheses
internal questions
uncertainty
reflection
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List

import re

_EVIDENCE_CONTROL_CHAR_RE = re.compile(
    r'\x1b\[[0-9;]*[A-Za-z]|[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]'
)


@dataclass
class CognitiveWorkspace:

    cycle_id: str

    input_text: str

    attention: str = ""

    entities: List[Dict[str, Any]] = field(
        default_factory=list
    )

    concepts: List[str] = field(
        default_factory=list
    )

    memories: List[Dict[str, Any]] = field(
        default_factory=list
    )

    evidence: List[Dict[str, Any]] = field(
        default_factory=list
    )

    hypotheses: List[str] = field(
        default_factory=list
    )

    internal_questions: List[str] = field(
        default_factory=list
    )

    confidence: float = 0.0

    uncertainty: float = 1.0

    contradictions: List[Dict[str, Any]] = field(
        default_factory=list
    )

    reflection: Dict[str, Any] = field(
        default_factory=dict
    )

    def add_evidence(
        self,
        source,
        content,
        confidence
    ):

        if isinstance(content, str):

            content = _EVIDENCE_CONTROL_CHAR_RE.sub(
                "", content
            ).strip()

            if not content:
                return

        for existing in self.evidence:

            if (
                existing.get("source") == source
                and existing.get("content") == content
            ):
                return

        self.evidence.append({

            "source":
                source,

            "content":
                content,

            "confidence":
                confidence
        })

    def add_question(
        self,
        question
    ):

        if question not in (
            self.internal_questions
        ):

            self.internal_questions.append(
                question
            )

    def add_hypothesis(
        self,
        hypothesis
    ):

        if hypothesis not in (
            self.hypotheses
        ):

            self.hypotheses.append(
                hypothesis
            )

    def snapshot(self):

        return {

            "cycle_id":
                self.cycle_id,

            "input":
                self.input_text,

            "attention":
                self.attention,

            "entities":
                self.entities,

            "concepts":
                self.concepts,

            "memories":
                len(
                    self.memories
                ),

            "evidence":
                self.evidence,

            "hypotheses":
                self.hypotheses,

            "internal_questions":
                self.internal_questions,

            "confidence":
                self.confidence,

            "uncertainty":
                self.uncertainty,

            "contradictions":
                self.contradictions,

            "reflection":
                self.reflection
        }
