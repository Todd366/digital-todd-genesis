# Digital Todd Genesis

# Clean Core V1 — Phase 2B.5
# Canonical Contract Evidence Audit

---

## Purpose

Phase 2B established functional roles and identified possible interface
mismatches.

Phase 2B.5 deepens that evidence before canonical interfaces are designed.

This phase does NOT:

- delete files
- rename files
- move files
- modify application logic
- select a canonical owner automatically
- declare interface candidates to be confirmed bugs

The purpose is evidence collection.

---

# Evidence Sources

The audit examines:

1. Callable signatures
2. Constructor and method parameters
3. Return annotations
4. Attribute access
5. Method calls
6. Instantiation patterns
7. Return-value patterns
8. Event terminology
9. State terminology
10. Mode terminology
11. Memory terminology
12. Knowledge terminology
13. Reasoning terminology
14. Reflection terminology
15. Learning terminology
16. Persistence operations
17. Test references
18. Runtime and entrypoint structures

---

# Critical Principle

A canonical interface must be derived from actual system behaviour.

It must NOT be derived only from:

- filenames
- class names
- directory structure
- conceptual similarity
- architectural preference

The implementation evidence must be understood first.

---

# Current High-Risk Area

The primary known compatibility candidate remains:

`core/cognitive_os/cycle.py`

against:

`core/cognitive_os/kernel.py`

Phase 2B identified potential calls involving the `CognitiveKernel`
interface.

Phase 2B.5 expands the evidence by examining:

- method signatures
- attribute access
- calls
- return values
- assignments
- imports
- surrounding cognitive modules

The result remains a REVIEW CANDIDATE until runtime behaviour and complete
dependency relationships are verified.

---

# Canonical Contract Candidates

The following contracts are proposed as design subjects:

1. Cognitive Event
2. Cognitive State
3. Cognitive Mode
4. Memory
5. Knowledge
6. Reasoning
7. Reflection
8. Learning
9. Orchestration
10. Runtime
11. Persistence

These are contract categories.

They are NOT yet assigned to specific implementation modules.

---

# Canonical Ownership Rule

No module is automatically declared canonical.

No module is automatically declared legacy.

No module is automatically declared redundant.

Ownership must be established through evidence.

---

# Proposed Evidence-to-Design Process

EXISTING MODULES

        ↓

OBSERVED INTERFACES

        ↓

OBSERVED CONSUMERS

        ↓

OBSERVED PROVIDERS

        ↓

OBSERVED STATE OWNERSHIP

        ↓

OBSERVED PERSISTENCE

        ↓

OBSERVED RUNTIME PATHS

        ↓

CANONICAL CONTRACT DESIGN

        ↓

ADAPTERS

        ↓

INTEGRATION

        ↓

TESTING

        ↓

MIGRATION

---

# Required Human Decisions

Before Phase 2C implementation, determine:

## 1. Cognitive Event

What object represents a cognitive event?

Required questions:

- Does every event have an ID?
- Does every event have a timestamp?
- Does it have a type?
- Does it contain payload data?
- Is event emission synchronous or asynchronous?
- Who owns event creation?
- Who owns event persistence?

---

## 2. Cognitive State

Determine:

- What is the canonical state object?
- Who owns it?
- Who may mutate it?
- Are transitions explicit?
- Can state be persisted?
- Can state be restored?

---

## 3. Cognitive Mode

Determine:

- What modes exist?
- Who owns the current mode?
- Who may change the mode?
- Is mode part of state?
- Does `set_mode()` belong to the kernel,
  state machine, or orchestrator?

---

## 4. Memory

Determine:

- What is short-term memory?
- What is long-term memory?
- Who owns recall?
- Who owns storage?
- What is the persistence boundary?

---

## 5. Knowledge

Determine:

- What is knowledge?
- How is knowledge represented?
- Is knowledge separate from memory?
- Who retrieves it?
- Who updates it?

---

## 6. Reasoning

Determine:

- What module performs reasoning?
- What inputs does reasoning require?
- What does reasoning return?
- Does reasoning mutate state?
- Does reasoning emit events?

---

## 7. Reflection

Determine:

- What is reflection?
- What data does it inspect?
- Does reflection produce learning signals?
- Does reflection alter the self-model?

---

## 8. Learning

Determine:

- What is learned?
- What is updated?
- Who owns rule changes?
- Where are learned changes persisted?

---

## 9. Orchestration

Determine:

- What is the primary coordinator?
- What is the role of `cycle.py`?
- What is the role of `kernel.py`?
- What is the role of `state_machine.py`?
- What is the role of semantic orchestration?
- What is the role of grounded orchestration?

---

## 10. Runtime

Determine:

- What is the external execution boundary?
- What enters the system?
- What leaves the system?
- Does runtime own lifecycle?
- Does runtime own persistence?

---

# Phase 2C Entry Criteria

Phase 2C should begin only after:

1. Contract evidence is reviewed.
2. The cycle/kernel mismatch is understood.
3. State ownership is identified.
4. Event ownership is identified.
5. Persistence ownership is identified.
6. Orchestrator responsibilities are clarified.
7. Runtime boundaries are understood.

---

# Preservation Status

Application files deleted:

0

Application files renamed:

0

Application files moved:

0

Application logic modified:

0

---

# Next Phase

PHASE 2C — CANONICAL INTERFACE DESIGN

The next phase should convert evidence into explicit contracts.

The first implementation target should be the smallest stable contracts
that allow existing components to communicate without requiring immediate
architectural consolidation.

