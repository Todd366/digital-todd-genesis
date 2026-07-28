"""
Genesis Epistemic Learning Loop.

This module connects the Build 002.5 primitives into
a single deterministic lifecycle.

The lifecycle is:

ASSESS
    ↓
DETECT GAP
    ↓
GENERATE INQUIRY
    ↓
VALUE INFORMATION
    ↓
PRIORITISE
    ↓
PLAN RESEARCH
    ↓
ACQUIRE / VALIDATE EVIDENCE
    ↓
UPDATE KNOWLEDGE
    ↓
VERIFY LEARNING
    ↓
REASSESS
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from core.epistemic.gap_detector import (
    KnowledgeGapDetector,
)

from core.epistemic.inquiry import (
    InquiryGenerator,
)

from core.epistemic.information_value import (
    InformationValueEngine,
)

from core.epistemic.prioritisation import (
    InquiryPrioritiser,
)

from core.epistemic.research import (
    ResearchTask,
)

from core.epistemic.evidence import (
    Evidence,
)

from core.epistemic.learning import (
    LearningEvent,
)

from core.epistemic.verification import (
    LearningVerifier,
)


@dataclass
class EpistemicLearningLoop:

    def __post_init__(self) -> None:
        self.detector = KnowledgeGapDetector()
        self.inquiry_generator = InquiryGenerator()
        self.information_value = (
            InformationValueEngine()
        )
        self.prioritiser = InquiryPrioritiser()
        self.verifier = LearningVerifier()

    def assess(
        self,
        subject: str,
        confidence: float,
        evidence_count: int = 0,
        conflicting_evidence: bool = False,
        outdated: bool = False,
        incomplete: bool = False,
        validated: bool = True,
        performance_error: float | None = None,
    ) -> dict[str, Any]:

        assessment = self.detector.assess(
            subject=subject,
            confidence=confidence,
            evidence_count=evidence_count,
            conflicting_evidence=conflicting_evidence,
            outdated=outdated,
            incomplete=incomplete,
            validated=validated,
            performance_error=performance_error,
        )

        result = {
            "assessment": assessment,
            "inquiry": None,
            "information_value": None,
            "priority": None,
            "research_task": None,
        }

        if assessment.requires_learning():

            inquiry = self.inquiry_generator.generate(
                assessment
            )

            value = self.information_value.score(
                confidence=assessment.confidence,
                importance=0.8,
                decision_impact=0.8,
            )

            priority = self.prioritiser.prioritise(
                inquiry_id=inquiry.inquiry_id,
                information_value=value,
            )

            task = ResearchTask(
                inquiry_id=inquiry.inquiry_id,
                question=inquiry.question,
                priority=priority.priority,
            )

            result.update(
                {
                    "inquiry": inquiry,
                    "information_value": value,
                    "priority": priority,
                    "research_task": task,
                }
            )

        return result

    def learn(
        self,
        subject: str,
        previous_confidence: float,
        new_confidence: float,
        evidence: list[Evidence],
    ) -> LearningEvent:

        return LearningEvent(
            subject=subject,
            previous_confidence=previous_confidence,
            new_confidence=new_confidence,
            evidence_count=len(evidence),
        )

    def verify_learning(
        self,
        baseline_error: float,
        post_learning_error: float,
        minimum_improvement: float = 0.05,
    ):

        return self.verifier.verify(
            baseline_error=baseline_error,
            post_learning_error=post_learning_error,
            minimum_improvement=minimum_improvement,
        )
