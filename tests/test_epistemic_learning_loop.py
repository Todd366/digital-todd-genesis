from core.epistemic.state import (
    EpistemicState,
)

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

from core.epistemic.contradiction import (
    ContradictionEngine,
)

from core.epistemic.learning import (
    LearningEvent,
)

from core.epistemic.verification import (
    LearningVerifier,
)

from core.epistemic.loop import (
    EpistemicLearningLoop,
)


def test_epistemic_learning_loop():
    """
    End-to-end epistemic learning loop integration test.

    Preserves the original BUILD 002.5 script-style
    assertions while making them discoverable by pytest.
    """


    print()
    print("============================================================")
    print("BUILD 002.5 — EPISTEMIC LEARNING LOOP TESTS")
    print("============================================================")


    print()
    print("===== 1. KNOWLEDGE GAP DETECTION =====")

    detector = KnowledgeGapDetector()

    unknown = detector.assess(
        subject="quantum computing",
        confidence=0.0,
        evidence_count=0,
    )

    assert unknown.state == EpistemicState.UNKNOWN
    assert unknown.requires_learning()

    print("[PASS] UNKNOWN state")


    uncertain = detector.assess(
        subject="market direction",
        confidence=0.3,
        evidence_count=3,
    )

    assert uncertain.state == EpistemicState.UNCERTAIN
    assert uncertain.requires_learning()

    print("[PASS] UNCERTAIN state")


    conflicted = detector.assess(
        subject="business health",
        confidence=0.6,
        evidence_count=4,
        conflicting_evidence=True,
    )

    assert conflicted.state == EpistemicState.CONFLICTED

    print("[PASS] CONFLICTED state")


    outdated = detector.assess(
        subject="current technology",
        confidence=0.8,
        evidence_count=5,
        outdated=True,
    )

    assert outdated.state == EpistemicState.OUTDATED

    print("[PASS] OUTDATED state")


    incomplete = detector.assess(
        subject="business financial health",
        confidence=0.7,
        evidence_count=4,
        incomplete=True,
    )

    assert incomplete.state == EpistemicState.INCOMPLETE

    print("[PASS] INCOMPLETE state")


    unvalidated = detector.assess(
        subject="system improvement hypothesis",
        confidence=0.7,
        evidence_count=2,
        validated=False,
    )

    assert unvalidated.state == EpistemicState.UNVALIDATED

    print("[PASS] UNVALIDATED state")


    performance_gap = detector.assess(
        subject="prediction model",
        confidence=0.8,
        evidence_count=10,
        performance_error=0.5,
    )

    assert (
        performance_gap.state
        == EpistemicState.PERFORMANCE_GAP
    )

    print("[PASS] PERFORMANCE_GAP state")


    sufficient = detector.assess(
        subject="known fact",
        confidence=0.9,
        evidence_count=10,
    )

    assert sufficient.state == EpistemicState.SUFFICIENT
    assert not sufficient.requires_learning()

    print("[PASS] SUFFICIENT state")


    print()
    print("===== 2. INQUIRY GENERATION =====")

    generator = InquiryGenerator()

    inquiry = generator.generate(
        uncertain
    )

    assert inquiry.subject == "market direction"
    assert len(inquiry.question) > 0
    assert len(inquiry.expected_information) > 0

    print("[PASS] Inquiry generation")


    print()
    print("===== 3. INFORMATION VALUE =====")

    value_engine = InformationValueEngine()

    value = value_engine.score(
        confidence=0.2,
        importance=0.8,
        decision_impact=0.8,
    )

    assert 0.0 <= value <= 1.0
    assert value > 0

    print("[PASS] Information value")


    print()
    print("===== 4. INQUIRY PRIORITISATION =====")

    prioritiser = InquiryPrioritiser()

    priority = prioritiser.prioritise(
        inquiry_id=inquiry.inquiry_id,
        information_value=value,
    )

    assert priority.priority in {
        "low",
        "medium",
        "high",
    }

    print("[PASS] Inquiry prioritisation")


    print()
    print("===== 5. RESEARCH TASK =====")

    task = ResearchTask(
        inquiry_id=inquiry.inquiry_id,
        question=inquiry.question,
        priority=priority.priority,
    )

    assert task.status == "planned"

    task.start()

    assert task.status == "active"

    task.complete()

    assert task.status == "completed"

    print("[PASS] Research task lifecycle")


    print()
    print("===== 6. EVIDENCE VALIDATION =====")

    evidence = Evidence(
        claim="The system improves after learning",
        source="synthetic_experiment",
        reliability=0.9,
        relevance=0.9,
        directness=0.9,
    )

    assert evidence.validity_score() > 0.5
    assert evidence.is_strong()

    print("[PASS] Evidence validation")


    print()
    print("===== 7. CONTRADICTION DETECTION =====")

    contradiction_engine = ContradictionEngine()

    conflict = contradiction_engine.compare(
        claim="The intervention improves performance",
        supporting_sources=[
            "experiment_A",
        ],
        opposing_sources=[
            "experiment_B",
        ],
    )

    assert conflict.conflicted

    print("[PASS] Contradiction detection")


    no_conflict = contradiction_engine.compare(
        claim="The intervention improves performance",
        supporting_sources=[
            "experiment_A",
        ],
        opposing_sources=[],
    )

    assert not no_conflict.conflicted

    print("[PASS] Non-conflicted evidence")


    print()
    print("===== 8. LEARNING UPDATE =====")

    learning = LearningEvent(
        subject="prediction accuracy",
        previous_confidence=0.4,
        new_confidence=0.8,
        evidence_count=3,
    )

    assert abs(learning.confidence_delta() - 0.4) < 1e-9
    assert not learning.verified

    learning.mark_verified()

    assert learning.verified

    print("[PASS] Learning update")


    print()
    print("===== 9. LEARNING VERIFICATION =====")

    verifier = LearningVerifier()

    verification = verifier.verify(
        baseline_error=0.50,
        post_learning_error=0.20,
    )

    assert verification.improved
    assert verification.meaningful
    assert verification.improvement == 0.30

    print("[PASS] Successful learning verification")


    failed_learning = verifier.verify(
        baseline_error=0.50,
        post_learning_error=0.60,
    )

    assert not failed_learning.improved
    assert not failed_learning.meaningful

    print("[PASS] Failed learning detection")


    print()
    print("===== 10. FULL EPISTEMIC LOOP =====")

    loop = EpistemicLearningLoop()

    result = loop.assess(
        subject="business cash-flow visibility",
        confidence=0.2,
        evidence_count=1,
        incomplete=True,
    )

    assessment = result["assessment"]
    generated_inquiry = result["inquiry"]
    generated_priority = result["priority"]
    generated_task = result["research_task"]

    assert assessment.requires_learning()
    assert generated_inquiry is not None
    assert generated_priority is not None
    assert generated_task is not None

    print("[PASS] Assessment")
    print("[PASS] Knowledge gap")
    print("[PASS] Inquiry")
    print("[PASS] Information value")
    print("[PASS] Prioritisation")
    print("[PASS] Research planning")


    learning_event = loop.learn(
        subject="business cash-flow visibility",
        previous_confidence=0.2,
        new_confidence=0.8,
        evidence=[
            evidence,
        ],
    )

    assert abs(
        learning_event.confidence_delta() - 0.6
    ) < 1e-9

    assert abs(
        learning_event.improvement() - 0.6
    ) < 1e-9

    assert learning_event.evidence_count == 1

    serialized = learning_event.to_dict()

    assert "improvement" in serialized
    assert "confidence_delta" in serialized

    assert abs(
        serialized["improvement"] - 0.6
    ) < 1e-9

    assert abs(
        serialized["confidence_delta"] - 0.6
    ) < 1e-9

    assert (
        serialized["improvement"]
        == serialized["confidence_delta"]
    )

    print("[PASS] Canonical LearningEvent serialization")
    print("[PASS] Legacy confidence_delta compatibility")
    print("[PASS] LearningEvent values agree")

    print()
    print("===== 10A. CONFIDENCE TRANSITION REGRESSION =====")

    positive_learning = LearningEvent(
        subject="positive confidence transition",
        previous_confidence=0.2,
        new_confidence=0.8,
        evidence_count=2,
    )

    positive_payload = positive_learning.to_dict()

    assert abs(
        positive_learning.improvement() - 0.6
    ) < 1e-9

    assert abs(
        positive_learning.confidence_delta() - 0.6
    ) < 1e-9

    assert abs(
        positive_payload["improvement"] - 0.6
    ) < 1e-9

    assert abs(
        positive_payload["confidence_delta"] - 0.6
    ) < 1e-9

    negative_learning = LearningEvent(
        subject="negative confidence transition",
        previous_confidence=0.8,
        new_confidence=0.2,
        evidence_count=2,
    )

    negative_payload = negative_learning.to_dict()

    assert abs(
        negative_learning.improvement() + 0.6
    ) < 1e-9

    assert abs(
        negative_learning.confidence_delta() + 0.6
    ) < 1e-9

    assert abs(
        negative_payload["improvement"] + 0.6
    ) < 1e-9

    assert abs(
        negative_payload["confidence_delta"] + 0.6
    ) < 1e-9

    neutral_learning = LearningEvent(
        subject="neutral confidence transition",
        previous_confidence=0.5,
        new_confidence=0.5,
        evidence_count=0,
    )

    neutral_payload = neutral_learning.to_dict()

    assert abs(
        neutral_learning.improvement()
    ) < 1e-9

    assert abs(
        neutral_learning.confidence_delta()
    ) < 1e-9

    assert abs(
        neutral_payload["improvement"]
    ) < 1e-9

    assert abs(
        neutral_payload["confidence_delta"]
    ) < 1e-9

    print("[PASS] Positive confidence transition")
    print("[PASS] Negative confidence transition")
    print("[PASS] Zero confidence transition")
    print("[PASS] Serialization compatibility regression")

    assert abs(learning_event.confidence_delta() - 0.6) < 1e-9
    assert learning_event.evidence_count == 1

    print("[PASS] Knowledge update")


    loop_verification = loop.verify_learning(
        baseline_error=0.50,
        post_learning_error=0.20,
    )

    assert loop_verification.improved
    assert loop_verification.meaningful

    print("[PASS] Learning verification")


    print()
    print("===== 11. FINAL EPISTEMIC STATE OUTPUT =====")

    print(
        "ASSESSMENT:",
        assessment.to_dict(),
    )

    print(
        "INQUIRY:",
        generated_inquiry.to_dict(),
    )

    print(
        "PRIORITY:",
        generated_priority,
    )

    print(
        "RESEARCH TASK:",
        generated_task.to_dict(),
    )

    print(
        "EVIDENCE:",
        evidence.to_dict(),
    )

    print(
        "LEARNING EVENT:",
        learning_event.to_dict(),
    )

    print(
        "VERIFICATION:",
        loop_verification.to_dict(),
    )


    print()
    print("============================================================")
    print("[PASS] BUILD 002.5 — EPISTEMIC LEARNING LOOP v0.1")
    print("============================================================")
