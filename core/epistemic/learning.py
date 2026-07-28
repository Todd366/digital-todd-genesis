from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import math
import uuid


def clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


@dataclass
class Evidence:
    """
    Evidence used to update an epistemic assessment.

    Evidence is explicitly separated from belief.
    """

    claim: str
    source_type: str
    source_reference: str

    strength: float = 0.5
    supports_claim: bool = True

    evidence_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    def __post_init__(self) -> None:
        self.strength = clamp(self.strength)

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "claim": self.claim,
            "source_type": self.source_type,
            "source_reference": self.source_reference,
            "strength": self.strength,
            "supports_claim": self.supports_claim,
        }


@dataclass
class EpistemicAssessment:
    """
    Current confidence in a claim.

    This represents an epistemic state,
    not objective truth.
    """

    subject: str
    claim: str

    confidence: float = 0.5

    assessment_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    evidence_ids: list[str] = field(
        default_factory=list
    )

    def __post_init__(self) -> None:
        self.confidence = clamp(self.confidence)

    def add_evidence(
        self,
        evidence_id: str,
    ) -> None:
        if evidence_id not in self.evidence_ids:
            self.evidence_ids.append(evidence_id)

    def to_dict(self) -> dict[str, Any]:
        return {
            "assessment_id": self.assessment_id,
            "subject": self.subject,
            "claim": self.claim,
            "confidence": self.confidence,
            "evidence_ids": list(self.evidence_ids),
        }


@dataclass
class KnowledgeGap:
    """
    Represents uncertainty that requires investigation.
    """

    subject: str
    description: str

    severity: float = 0.5

    gap_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    resolved: bool = False

    def __post_init__(self) -> None:
        self.severity = clamp(self.severity)

    def resolve(self) -> None:
        self.resolved = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "gap_id": self.gap_id,
            "subject": self.subject,
            "description": self.description,
            "severity": self.severity,
            "resolved": self.resolved,
        }


class KnowledgeGapDetector:
    """
    Detects whether an epistemic assessment
    contains insufficient confidence.
    """

    def detect(
        self,
        assessment: EpistemicAssessment,
        threshold: float = 0.7,
    ) -> KnowledgeGap | None:

        if assessment.confidence < threshold:
            return KnowledgeGap(
                subject=assessment.subject,
                description=(
                    f"Confidence below threshold for claim: "
                    f"{assessment.claim}"
                ),
                severity=1.0 - assessment.confidence,
            )

        return None


@dataclass
class Inquiry:
    """
    Question generated from a knowledge gap.
    """

    subject: str
    question: str

    inquiry_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "inquiry_id": self.inquiry_id,
            "subject": self.subject,
            "question": self.question,
        }


class InformationValueEngine:
    """
    Estimates the value of resolving an uncertainty.

    Value is intentionally deterministic in R16.
    """

    def calculate(
        self,
        assessment: EpistemicAssessment,
        gap: KnowledgeGap,
    ) -> float:

        uncertainty = 1.0 - assessment.confidence

        return clamp(
            (uncertainty + gap.severity) / 2.0
        )


@dataclass
class ResearchTask:
    """
    A controlled research task generated from an inquiry.
    """

    inquiry_id: str
    information_value: float

    research_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    completed: bool = False

    def complete(self) -> None:
        self.completed = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "research_id": self.research_id,
            "inquiry_id": self.inquiry_id,
            "information_value": self.information_value,
            "completed": self.completed,
        }


class InquiryPrioritiser:
    """
    Selects the highest-value inquiry.
    """

    def prioritise(
        self,
        inquiries: list[tuple[Inquiry, float]],
    ) -> tuple[Inquiry, float] | None:

        if not inquiries:
            return None

        return max(
            inquiries,
            key=lambda item: item[1],
        )


class ContradictionEngine:
    """
    Detects conflicting evidence.

    R16 uses a deterministic rule:
    positive and negative evidence both present.
    """

    def detect(
        self,
        evidence: list[Evidence],
    ) -> bool:

        supports = any(
            item.supports_claim
            for item in evidence
        )

        contradicts = any(
            not item.supports_claim
            for item in evidence
        )

        return supports and contradicts


class LearningVerifier:
    """
    Verifies whether a learning event represents
    meaningful epistemic improvement.
    """

    def verify(
        self,
        previous_confidence: float,
        new_confidence: float,
        evidence_count: int,
    ) -> bool:

        return (
            evidence_count > 0
            and new_confidence > previous_confidence
        )


@dataclass
class LearningEvent:
    """
    Records an epistemic update.
    """

    subject: str
    previous_confidence: float
    new_confidence: float
    evidence_count: int

    verified: bool = False

    learning_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    def __post_init__(self) -> None:
        self.previous_confidence = clamp(
            self.previous_confidence
        )

        self.new_confidence = clamp(
            self.new_confidence
        )

    def improvement(self) -> float:
        return (
            self.new_confidence
            - self.previous_confidence
        )

    def confidence_delta(self) -> float:
        """
        Backward-compatible alias for improvement().

        Returns the change in confidence produced by
        this learning event.
        """
        return self.improvement()


    def mark_verified(self) -> None:
        """
        Mark this learning event as verified.
        """
        self.verified = True


    def to_dict(self) -> dict[str, Any]:
        return {
            "learning_id": self.learning_id,
            "subject": self.subject,
            "previous_confidence": self.previous_confidence,
            "new_confidence": self.new_confidence,
            "evidence_count": self.evidence_count,
            "verified": self.verified,
            "improvement": self.improvement(),
            "confidence_delta": self.confidence_delta(),
        }


@dataclass
class EpistemicState:
    """
    Persistent epistemic representation.

    Tracks assessments, gaps, inquiries,
    evidence, and learning events.
    """

    assessments: list[EpistemicAssessment] = field(
        default_factory=list
    )

    knowledge_gaps: list[KnowledgeGap] = field(
        default_factory=list
    )

    inquiries: list[Inquiry] = field(
        default_factory=list
    )

    evidence: list[Evidence] = field(
        default_factory=list
    )

    learning_events: list[LearningEvent] = field(
        default_factory=list
    )

    def add_assessment(
        self,
        assessment: EpistemicAssessment,
    ) -> None:
        self.assessments.append(assessment)

    def add_gap(
        self,
        gap: KnowledgeGap,
    ) -> None:
        self.knowledge_gaps.append(gap)

    def add_inquiry(
        self,
        inquiry: Inquiry,
    ) -> None:
        self.inquiries.append(inquiry)

    def add_evidence(
        self,
        evidence: Evidence,
    ) -> None:
        self.evidence.append(evidence)

    def add_learning_event(
        self,
        event: LearningEvent,
    ) -> None:
        self.learning_events.append(event)

    def to_dict(self) -> dict[str, Any]:
        return {
            "assessments": [
                item.to_dict()
                for item in self.assessments
            ],
            "knowledge_gaps": [
                item.to_dict()
                for item in self.knowledge_gaps
            ],
            "inquiries": [
                item.to_dict()
                for item in self.inquiries
            ],
            "evidence": [
                item.to_dict()
                for item in self.evidence
            ],
            "learning_events": [
                item.to_dict()
                for item in self.learning_events
            ],
        }


class EpistemicLearningLoop:
    """
    Executes a complete deterministic epistemic cycle.

    ASSESS
    -> GAP
    -> INQUIRY
    -> VALUE
    -> PRIORITISE
    -> RESEARCH
    -> EVIDENCE
    -> UPDATE
    -> VERIFY
    -> REASSESS
    """

    def __init__(self) -> None:
        self.gap_detector = KnowledgeGapDetector()
        self.value_engine = InformationValueEngine()
        self.prioritiser = InquiryPrioritiser()
        self.contradiction_engine = ContradictionEngine()
        self.verifier = LearningVerifier()

    def run_cycle(
        self,
        assessment: EpistemicAssessment,
        evidence: list[Evidence],
    ) -> dict[str, Any]:

        epistemic_state = EpistemicState()

        epistemic_state.add_assessment(
            assessment
        )

        gap = self.gap_detector.detect(
            assessment
        )

        # R17.2 evidence-driven reassessment
        #
        # A high-confidence assessment does not become
        # permanently closed to new evidence.
        #
        # If no knowledge gap exists but new evidence has
        # arrived, the system must still process that evidence
        # and create a new learning event.
        #
        # Only return "no_learning_required" when BOTH:
        #
        #   1. No knowledge gap exists.
        #   2. No new evidence was supplied.
        #
        # This distinguishes:
        #
        #   "There is nothing new to learn."
        #
        # from:
        #
        #   "New evidence has arrived and the claim
        #    must be reassessed."

        if gap is None and not evidence:
            return {
                "status": "no_learning_required",
                "assessment": assessment.to_dict(),
                "epistemic_state": epistemic_state.to_dict(),
            }

        if gap is None:
            gap = KnowledgeGap(
                subject=assessment.subject,
                description=(
                    "New evidence requires reassessment "
                    "of an existing epistemic assessment."
                ),
                severity=0.0,
            )

        epistemic_state.add_gap(
            gap
        )

        inquiry = Inquiry(
            subject=assessment.subject,
            question=(
                f"What evidence can verify or improve "
                f"confidence in the claim: "
                f"{assessment.claim}"
            ),
        )

        epistemic_state.add_inquiry(
            inquiry
        )

        information_value = (
            self.value_engine.calculate(
                assessment,
                gap,
            )
        )

        priority = self.prioritiser.prioritise(
            [
                (
                    inquiry,
                    information_value,
                )
            ]
        )

        if priority is None:
            raise RuntimeError(
                "Inquiry prioritisation failed."
            )

        research_task = ResearchTask(
            inquiry_id=inquiry.inquiry_id,
            information_value=information_value,
        )

        research_task.complete()

        for item in evidence:
            epistemic_state.add_evidence(
                item
            )

            assessment.add_evidence(
                item.evidence_id
            )

        contradiction_detected = (
            self.contradiction_engine.detect(
                evidence
            )
        )

        supporting_strength = sum(
            item.strength
            for item in evidence
            if item.supports_claim
        )

        contradicting_strength = sum(
            item.strength
            for item in evidence
            if not item.supports_claim
        )

        total_strength = (
            supporting_strength
            + contradicting_strength
        )

        if total_strength == 0:
            new_confidence = assessment.confidence
        else:
            evidence_balance = (
                supporting_strength
                - contradicting_strength
            ) / total_strength

            # R16.1 confidence update
            #
            # Evidence balance determines direction.
            # Evidence strength determines magnitude.
            #
            # Strong, consistent supporting evidence can
            # move a low-confidence assessment across the
            # investigation threshold when justified.
            #
            # The final confidence remains bounded [0.0, 1.0].

            evidence_strength = clamp(
                total_strength / max(
                    len(evidence),
                    1,
                )
            )

            update = (
                evidence_balance
                * evidence_strength
                * 0.75
                * (1.0 - assessment.confidence)
            )

            new_confidence = clamp(
                assessment.confidence
                + update
            )

        previous_confidence = (
            assessment.confidence
        )

        assessment.confidence = (
            new_confidence
        )

        verified = self.verifier.verify(
            previous_confidence,
            new_confidence,
            len(evidence),
        )

        learning_event = LearningEvent(
            subject=assessment.subject,
            previous_confidence=previous_confidence,
            new_confidence=new_confidence,
            evidence_count=len(evidence),
            verified=verified,
        )

        epistemic_state.add_learning_event(
            learning_event
        )

        if (
            not contradiction_detected
            and new_confidence >= 0.7
        ):
            gap.resolve()

        return {
            "status": "learning_cycle_complete",
            "assessment": assessment.to_dict(),
            "knowledge_gap": gap.to_dict(),
            "inquiry": inquiry.to_dict(),
            "information_value": information_value,
            "research_task": research_task.to_dict(),
            "contradiction_detected": (
                contradiction_detected
            ),
            "learning_event": (
                learning_event.to_dict()
            ),
            "epistemic_state": (
                epistemic_state.to_dict()
            ),
        }
