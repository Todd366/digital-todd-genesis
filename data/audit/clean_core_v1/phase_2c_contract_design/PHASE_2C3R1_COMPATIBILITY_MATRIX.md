# Digital Todd Genesis

# Clean Core V1 — Phase 2C.3R1
# Canonical Contract Compatibility Matrix

---

## Purpose

Phase 2C.3R1 compares the draft canonical contracts from Phase 2C.2R1
against existing implementation evidence.

The goal is to determine:

> How well does each existing implementation satisfy each proposed contract?

This phase does NOT determine:

> Which implementation becomes canonical?

---

# Preservation Policy

This phase does NOT:

- delete files
- rename files
- move files
- modify application logic
- replace implementations
- implement adapters
- select canonical owners

All existing implementations remain preserved.

---

# Compatibility Status Vocabulary

## EXACT_COMPATIBLE

Available evidence indicates that the implementation appears to satisfy
the draft contract sufficiently for direct compatibility.

This is evidence-based, not a final architectural declaration.

---

## PARTIALLY_COMPATIBLE

The implementation provides some relevant contract behaviour but does not
yet demonstrate the complete required contract.

---

## ADAPTER_REQUIRED

Evidence indicates that the implementation has relevant functionality,
but an interface mismatch or semantic boundary likely requires an adapter.

---

## SEMANTICALLY_INCOMPATIBLE

The implementation's behaviour conflicts with the intended contract.

This status requires strong evidence and should not be assigned from naming
alone.

---

## UNKNOWN

Available evidence is insufficient to determine compatibility.

---

## REQUIRES_HUMAN_REVIEW

The implementation may be relevant, but architectural interpretation is
required before compatibility can be established.

---

# Important Principle

Compatibility is not ownership.

A module may be highly compatible with a contract without becoming the
canonical owner.

Likewise, a module may be a strong architectural candidate while still
requiring an adapter.

The process therefore remains:

```text
EVIDENCE
   |
   v
COMPATIBILITY
   |
   v
ADAPTER ANALYSIS
   |
   v
HUMAN ARCHITECTURAL REVIEW
   |
   v
OWNERSHIP DECISION

---

Adapter Principle

Where an existing implementation is valuable but does not directly satisfy
the canonical contract, the preferred migration path is:

LEGACY / EXISTING IMPLEMENTATION
             |
             v
       ADAPTER LAYER
             |
             v
   CANONICAL CONTRACT
             |
             v
       NEW CONSUMERS

The existing implementation should remain operational until compatibility
and migration are verified.

---

Cycle / Kernel Special Review

The cycle/kernel relationship remains explicitly unresolved.

The next verification must establish:

1. The actual runtime object assigned to "cycle.kernel".
2. Every method called on that object.
3. The actual methods exposed by "kernel.py".
4. Argument compatibility.
5. Return-value compatibility.
6. State ownership.
7. Mode ownership.
8. Event ownership.
9. Orchestration ownership.
10. Persistence boundaries.

No implementation change should occur until this review is complete.

---

Phase 2C.3R1 Completion Criteria

The phase is considered structurally complete when:

- Compatibility matrix exists.
- Adapter candidate matrix exists.
- Unresolved conflicts are recorded.
- Cycle/kernel compatibility review exists.
- Canonical ownership remains unresolved.
- Existing implementation remains untouched.

---

Next Phase

PHASE 2C.4 — OWNERSHIP AND ADAPTER ARCHITECTURE REVIEW

The next phase should:

1. Review compatibility evidence.
2. Resolve high-confidence contract ownership.
3. Separate canonical owners from adapters.
4. Define migration boundaries.
5. Define compatibility shims.
6. Resolve cycle/kernel architecture.
7. Produce explicit human-review decisions.

No destructive consolidation should occur until these decisions are recorded.

