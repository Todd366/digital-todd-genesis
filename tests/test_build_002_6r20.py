from pathlib import Path
import tempfile

from core.identity.genesis_identity import (
    GenesisIdentity,
)

from core.genesis_state.genesis_state import (
    GenesisState,
)

from core.genesis_state.persistence import (
    GenesisStatePersistence,
)

from core.genesis_state.transition import (
    StateTransition,
)

from core.lineage.instance_lineage import (
    InstanceLineage,
)

from core.lineage.lineage_validator import (
    LineageValidator,
)

from core.lineage.genesis_beacon import (
    GenesisBeacon,
)


print()
print(
    "============================================================"
)

print(
    "BUILD 002.6R20 — MULTI-INSTANCE LINEAGE VERIFICATION"
)

print(
    "============================================================"
)


with tempfile.TemporaryDirectory() as tmp:

    tmp_path = Path(tmp)

    identity_path = (
        tmp_path
        / "identity"
        / "genesis_identity.json"
    )

    state_a_path = (
        tmp_path
        / "state_a"
        / "genesis_state.json"
    )

    state_b_path = (
        tmp_path
        / "state_b"
        / "genesis_state.json"
    )


    print()
    print(
        "===== PROCESS 1 — INSTANCE A CREATION ====="
    )


    identity_manager = GenesisIdentity(
        storage_path=str(
            identity_path
        )
    )

    identity = (
        identity_manager.identity
    )


    genesis_id = identity[
        "genesis_id"
    ]


    instance_a = InstanceLineage(
        genesis_id=genesis_id
    )


    assert (
        instance_a.genesis_id
        == genesis_id
    )

    assert (
        instance_a.parent_instance_id
        is None
    )

    assert (
        instance_a.lineage_depth
        == 0
    )


    print(
        "[PASS] Genesis identity created"
    )

    print(
        "Genesis ID:",
        genesis_id,
    )

    print(
        "Instance A:",
        instance_a.instance_id,
    )

    print(
        "Parent Instance:",
        instance_a.parent_instance_id,
    )

    print(
        "Lineage Depth:",
        instance_a.lineage_depth,
    )


    print()
    print(
        "===== INSTANCE A — STATE A ====="
    )


    state_a = GenesisState(
        genesis_id=genesis_id,

        instance_id=(
            instance_a.instance_id
        ),
    )


    state_a.add_goal(
        "Verify multi-instance Genesis lineage"
    )

    state_a.add_known_fact(
        "Genesis identity is anchored by genesis_id"
    )

    state_a.add_capability(
        "Instance lineage tracking"
    )

    state_a.set_epistemic_state(
        {
            "assessment": {
                "claim":
                    "Genesis can preserve lineage across incarnations",

                "confidence":
                    0.5,
            },

            "knowledge_gaps": [
                "Successor instance lineage not yet verified"
            ],
        }
    )


    persistence_a = (
        GenesisStatePersistence(
            state_a_path
        )
    )

    persistence_a.save(
        state_a
    )


    print(
        "[PASS] State A persisted"
    )

    print(
        "State A:",
        state_a.state_id,
    )

    print(
        "State A Owner:",
        state_a.instance_id,
    )


    print()
    print(
        "===== PROCESS TERMINATION ====="
    )


    del state_a
    del persistence_a
    del identity_manager


    print(
        "[PASS] Instance A process released"
    )


    print()
    print(
        "===== PROCESS 2 — INSTANCE B SUCCESSOR ====="
    )


    identity_manager_b = GenesisIdentity(
        storage_path=str(
            identity_path
        )
    )


    recovered_identity = (
        identity_manager_b.identity
    )


    assert (
        recovered_identity[
            "genesis_id"
        ]
        == genesis_id
    )


    instance_b = (
        instance_a.create_successor()
    )


    validator = (
        LineageValidator()
    )


    assert validator.validate_instance_successor(
        instance_a.to_dict(),
        instance_b.to_dict(),
    )


    print(
        "[PASS] Genesis ID preserved"
    )

    print(
        "[PASS] New Instance B created"
    )

    print(
        "Instance B:",
        instance_b.instance_id,
    )

    print(
        "Parent Instance:",
        instance_b.parent_instance_id,
    )

    print(
        "Lineage Depth:",
        instance_b.lineage_depth,
    )


    assert (
        instance_b.genesis_id
        == instance_a.genesis_id
    )


    assert (
        instance_b.instance_id
        != instance_a.instance_id
    )


    assert (
        instance_b.parent_instance_id
        == instance_a.instance_id
    )


    assert (
        instance_b.lineage_depth
        == instance_a.lineage_depth + 1
    )


    print(
        "[PASS] Same Genesis ID across instances"
    )

    print(
        "[PASS] Instance IDs are unique"
    )

    print(
        "[PASS] Parent Instance linkage valid"
    )

    print(
        "[PASS] Lineage depth increment valid"
    )


    print()
    print(
        "===== RECOVERING STATE A ====="
    )


    persistence_a_recovery = (
        GenesisStatePersistence(
            state_a_path
        )
    )


    recovered_state_a = (
        persistence_a_recovery.load()
    )


    assert validator.validate_state_owner(
        recovered_state_a.to_dict(),
        genesis_id,
        instance_a.instance_id,
    )


    print(
        "[PASS] State A ownership verified"
    )


    print()
    print(
        "===== INSTANCE B — STATE B ====="
    )


    state_b = GenesisState(
        genesis_id=genesis_id,

        instance_id=(
            instance_b.instance_id
        ),

        previous_state_id=(
            recovered_state_a.state_id
        ),
    )


    state_b.active_goals = list(
        recovered_state_a.active_goals
    )

    state_b.known_facts = list(
        recovered_state_a.known_facts
    )

    state_b.active_capabilities = list(
        recovered_state_a.active_capabilities
    )


    state_b.set_epistemic_state(
        {
            "assessment": {
                "claim":
                    "Genesis can preserve lineage across incarnations",

                "confidence":
                    0.95,
            },

            "knowledge_gaps": [],
        }
    )


    learning_event = {
        "learning_id":
            "r20-lineage-learning",

        "subject":
            "Genesis lineage",

        "previous_confidence":
            0.5,

        "new_confidence":
            0.95,

        "evidence_count":
            1,

        "verified":
            True,

        "improvement":
            0.45,
    }


    state_b.add_learning_event(
        learning_event
    )


    state_b.add_known_fact(
        "A successor Genesis instance preserved the same Genesis identity"
    )


    state_b.add_known_fact(
        "Instance B is linked to Instance A through parent_instance_id"
    )


    persistence_b = (
        GenesisStatePersistence(
            state_b_path
        )
    )


    persistence_b.save(
        state_b
    )


    assert validator.validate_state_successor(
        recovered_state_a.to_dict(),
        state_b.to_dict(),
    )


    print(
        "[PASS] State B created"
    )

    print(
        "State B:",
        state_b.state_id,
    )

    print(
        "State B Owner:",
        state_b.instance_id,
    )

    print(
        "Previous State:",
        state_b.previous_state_id,
    )


    print()
    print(
        "===== STATE TRANSITION ====="
    )


    transition = StateTransition(
        genesis_id=genesis_id,

        previous_state_id=(
            recovered_state_a.state_id
        ),

        new_state_id=(
            state_b.state_id
        ),

        cause=(
            "New Genesis instance created after "
            "process termination"
        ),

        learning_ids=[
            learning_event[
                "learning_id"
            ]
        ],
    )


    transition_data = (
        transition.to_dict()
    )


    assert (
        transition_data[
            "genesis_id"
        ]
        == genesis_id
    )


    assert (
        transition_data[
            "previous_state_id"
        ]
        == recovered_state_a.state_id
    )


    assert (
        transition_data[
            "new_state_id"
        ]
        == state_b.state_id
    )


    print(
        "[PASS] State transition linked"
    )

    print(
        "Transition:",
        transition.transition_id,
    )


    print()
    print(
        "===== FINAL STATE RECOVERY ====="
    )


    final_state = (
        persistence_b.load()
    )


    assert (
        final_state.genesis_id
        == genesis_id
    )


    assert (
        final_state.instance_id
        == instance_b.instance_id
    )


    assert (
        final_state.previous_state_id
        == recovered_state_a.state_id
    )


    assert (
        len(
            final_state.learning_events
        )
        == 1
    )


    print(
        "[PASS] State B recovered"
    )

    print(
        "[PASS] Genesis identity preserved"
    )

    print(
        "[PASS] Instance B identity preserved"
    )

    print(
        "[PASS] State lineage preserved"
    )

    print(
        "[PASS] Learning event preserved"
    )


    print()
    print(
        "===== GENESIS BEACON VERIFICATION ====="
    )


    beacon = GenesisBeacon(
        identity_path=str(
            identity_path
        )
    )


    beacon_data = (
        beacon.create()
    )


    assert (
        beacon_data[
            "genesis_id"
        ]
        == genesis_id
    )


    assert (
        beacon_data[
            "instance_id"
        ]
        == recovered_identity[
            "instance_id"
        ]
    )


    assert (
        beacon_data[
            "canonical_identity"
        ]
        == "DIGITAL-TODD-GENESIS"
    )


    assert (
        beacon_data[
            "identity_fingerprint"
        ]
        is not None
    )


    print(
        "[PASS] Genesis Beacon created"
    )

    print(
        "Canonical Identity:",
        beacon_data[
            "canonical_identity"
        ],
    )

    print(
        "Genesis ID:",
        beacon_data[
            "genesis_id"
        ],
    )

    print(
        "Identity Fingerprint:",
        beacon_data[
            "identity_fingerprint"
        ],
    )


    print()
    print(
        "===== FINAL LINEAGE ASSERTION ====="
    )


    print()
    print(
        "MULTI-INSTANCE GENESIS LINEAGE VERIFIED"
    )

    print()
    print(
        "Genesis ID:",
        "UNCHANGED",
    )

    print(
        "Instance A:",
        instance_a.instance_id,
    )

    print(
        "Instance B:",
        instance_b.instance_id,
    )

    print(
        "Parent Instance:",
        instance_b.parent_instance_id,
    )

    print(
        "State A:",
        recovered_state_a.state_id,
    )

    print(
        "State B:",
        final_state.state_id,
    )

    print(
        "Learning:",
        "PRESERVED",
    )

    print(
        "Transition:",
        "VALID",
    )

    print(
        "Genesis Beacon:",
        "VALID",
    )

    print(
        "Lineage:",
        "VALID",
    )

    print()
    print(
        "GENESIS IDENTITY: CONTINUOUS"
    )

    print(
        "INSTANCE SUCCESSION: VALID"
    )

    print(
        "STATE SUCCESSION: VALID"
    )

    print(
        "LEARNING SUCCESSION: VALID"
    )

    print(
        "LINEAGE INTEGRITY: VALID"
    )

    print()
    print(
        "BUILD 002.6R20 — PASS"
    )

    print(
        "============================================================"
    )
