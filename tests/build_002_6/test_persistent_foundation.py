from core.identity.identity import IdentityProfile
from core.provenance.record import ProvenanceRecord
from core.world.world_state import (
WorldObservation,
WorldState,
)
from core.state.state_snapshot import (
StateSnapshot,
)
from core.state.transition import (
StateTransition,
)

print()
print("============================================================")
print("BUILD 002.6 — PERSISTENT FOUNDATION TEST")
print("============================================================")

print()
print("===== 1. IDENTITY =====")

identity = IdentityProfile(
name="Digital Todd",
identity_type="persistent_cognitive_system",
purpose=(
"Maintain continuity of identity, knowledge, "
"state, capability, and learning across time."
),
)

identity.add_principle(
"Distinguish observation from belief."
)

identity.add_principle(
"Distinguish information from verified learning."
)

identity.add_capability(
"Epistemic reasoning"
)

identity.add_limitation(
"No underlying intelligence model is currently attached."
)

assert identity.name == "Digital Todd"
assert len(identity.principles) == 2
assert len(identity.capabilities) == 1
assert len(identity.limitations) == 1

print("[PASS] Persistent identity")

print()
print("===== 2. PROVENANCE =====")

provenance = ProvenanceRecord(
source_type="synthetic_test",
source_reference="build_002_6_test",
acquisition_method="direct_test_generation",
reliability=0.9,
)

assert provenance.reliability == 0.9

print("[PASS] Provenance tracking")

print()
print("===== 3. WORLD OBSERVATION =====")

observation = WorldObservation(
subject="digital_todd_genesis",
description=(
"The epistemic learning loop passed "
"its targeted verification."
),
source_type="system_test",
source_reference="BUILD_002.5",
confidence=1.0,
)

world = WorldState(
domain="Digital Todd Genesis"
)

world.add_observation(
observation
)

assert world.observation_count() == 1

print("[PASS] World observation")

print()
print("===== 4. INITIAL STATE =====")

state_a = StateSnapshot(
identity_id=identity.identity_id
)

state_a.add_goal(
"Build a persistent cognitive architecture."
)

state_a.add_known_fact(
"Build 002.5 epistemic learning loop passed."
)

state_a.add_uncertainty(
"No underlying AI model is attached yet."
)

state_a.add_capability(
"Epistemic learning primitives"
)

state_a.attach_world_state(
world.state_id
)

assert len(state_a.active_goals) == 1
assert len(state_a.known_facts) == 1
assert len(state_a.uncertainties) == 1

print("[PASS] Initial state")

print()
print("===== 5. STATE EVOLUTION =====")

state_b = StateSnapshot(
identity_id=identity.identity_id,
previous_state_id=state_a.state_id,
)

state_b.add_goal(
"Build a persistent cognitive architecture."
)

state_b.add_known_fact(
"Build 002.5 epistemic learning loop passed."
)

state_b.add_known_fact(
"Build 002.6 persistent foundation passed."
)

state_b.add_capability(
"Persistent state representation"
)

state_b.attach_world_state(
world.state_id
)

transition = StateTransition(
previous_state_id=state_a.state_id,
new_state_id=state_b.state_id,
reason=(
"Successful completion of Build 002.6 "
"expanded the represented system state."
),
)

transition.add_changed_dimension(
"known_facts"
)

transition.add_changed_dimension(
"active_capabilities"
)

assert (
transition.previous_state_id
== state_a.state_id
)

assert (
transition.new_state_id
== state_b.state_id
)

assert len(
transition.changed_dimensions
) == 2

print("[PASS] State transition")

print()
print("===== 6. SERIALISATION =====")

identity_dict = identity.to_dict()
provenance_dict = provenance.to_dict()
world_dict = world.to_dict()
state_dict = state_b.to_dict()
transition_dict = transition.to_dict()

assert identity_dict["name"] == "Digital Todd"
assert provenance_dict["reliability"] == 0.9
assert world_dict["observation_count"] == 1
assert state_dict["previous_state_id"] == (
state_a.state_id
)
assert transition_dict["new_state_id"] == (
state_b.state_id
)

print("[PASS] Object serialisation")

print()
print("============================================================")
print("[PASS] BUILD 002.6 — PERSISTENT FOUNDATION")
print("============================================================")
