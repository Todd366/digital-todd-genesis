# Digital Todd Genesis
# Clean Core V1 — Orchestrator Family Review

## Purpose

This document records the current evidence regarding modules that may appear
similar because they contain names such as:

- orchestrator
- kernel
- cycle
- state machine
- runtime

Similar naming is NOT considered proof of duplication.

The modules must be evaluated by:

1. actual implementation
2. public interface
3. dependencies
4. consumers
5. runtime reachability
6. persistence behaviour
7. state ownership
8. event ownership
9. cognitive responsibility
10. compatibility with neighbouring modules

---

# Current Principle

The system will NOT delete modules merely because:

- names are similar
- classes are similar
- code appears conceptually overlapping
- a module currently has no internal consumers
- another module appears newer

Instead, the system will attempt to:

KEEP
INTEGRATE
REWIRE
WRAP
ADAPT
TEST
DOCUMENT

Deletion is outside the current phase.

---

# Important Current Observation

The following modules appear to represent potentially different generations
or architectural approaches:

- `core/cognitive_os/kernel.py`
- `core/cognitive_os/cycle.py`
- `core/cognitive_os/state_machine.py`
- `core/cognitive_os/semantic_orchestrator.py`
- `core/cognitive_os/grounded_orchestrator.py`
- `runtime/digital_todd_runtime.py`

This does NOT mean they are duplicates.

It means they require architectural role clarification.

---

# Compatibility Observation

The current evidence suggests that `core/cognitive_os/cycle.py`
expects a `CognitiveKernel` interface containing functionality such as:

- `set_mode(...)`
- event emission returning an event object with an `event_id`

The inspected `core/cognitive_os/kernel.py` currently exposes a different
interface in the supplied source:

- `emit(...)`
- `perceive(...)`
- `interpret(...)`
- `recall(...)`
- `reason(...)`
- `reflect(...)`
- `generate_response(...)`
- `learn(...)`
- `cycle(...)`

The supplied kernel source does not visibly expose `set_mode(...)`.

Therefore this is currently classified as:

POTENTIAL INTERFACE MISMATCH

It is NOT classified as:

DUPLICATE

It is NOT classified as:

DEAD CODE

It is NOT classified as:

FILE TO DELETE

---

# Required Next Decision

Before changing the architecture, determine:

1. Which module owns the canonical cognitive state.
2. Which module owns the canonical event bus.
3. Which module owns the cognitive cycle.
4. Which module owns persistent memory.
5. Which orchestrator is intended to become the primary high-level coordinator.
6. Whether the semantic orchestrator should remain as a lightweight reasoning layer.
7. Whether the grounded orchestrator should become the evidence-aware reasoning layer.
8. Whether the kernel should become the low-level cognitive substrate.
9. Whether the state machine should become the lifecycle authority.
10. Whether the runtime should become the external execution boundary.

Only after these roles are established should interfaces be adapted.

---

# Recommended Architecture Direction

The current evidence supports investigating an architecture similar to:

USER INPUT
    |
    v
RUNTIME BOUNDARY
    |
    v
CANONICAL COGNITIVE ORCHESTRATOR
    |
    +--------------------+
    |                    |
    v                    v
COGNITIVE KERNEL     STATE MACHINE
    |
    +--------------------+
    |                    |
    v                    v
MEMORY              KNOWLEDGE
    |
    +--------------------+
    |
    v
REASONING / EVIDENCE
    |
    v
REFLECTION
    |
    v
LEARNING
    |
    v
PERSISTENCE

This is a candidate architecture only.

It must be validated against the complete 213-file dependency graph.

---

# Preservation Rule

Every existing module remains preserved.

The goal is to make the existing system:

- cleaner
- more coherent
- more interoperable
- more testable
- more usable
- more maintainable

without prematurely discarding working components.

