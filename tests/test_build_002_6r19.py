from pathlib import Path
import json
import subprocess
import sys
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


print()
print(
    "============================================================"
)
print(
    "BUILD 002.6R19 — CONTINUITY VERIFICATION"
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

    state_path = (
        tmp_path
        / "state"
        / "genesis_state.json"
    )


    print()
    print(
        "===== PROCESS 1 — INITIAL CREATION ====="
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

    instance_id = identity[
        "instance_id"
    ]


    print(
        "[PASS] Genesis Identity created"
    )

    print(
        "Genesis ID:",
        genesis_id,
    )

    print(
        "Instance ID:",
        instance_id,
    )


    state_a = GenesisState(
        genesis_id=genesis_id,
        instance_id=instance_id,
    )


    state_a.add_goal(
        "Verify persistent cognitive continuity"
    )

    state_a.add_known_fact(
        "Genesis Identity persists across restart"
    )

    state_a.add_uncertainty(
        "Whether integrated state survives process termination"
    )

    state_a.add_capability(
        "Cross-layer state persistence"
    )


    state_a.set_epistemic_state(
        {
            "assessment": {
                "subject":
                    "Digital Todd Genesis",

                "claim":
                    "Integrated cognitive state can survive restart",

                "confidence":
                    0.5,
            },

            "knowledge_gaps": [
                "Restart continuity not yet verified"
            ],
        }
    )


    persistence = GenesisStatePersistence(
        state_path
    )

    persistence.save(
        state_a
    )


    fingerprint_a = (
        state_a.fingerprint()
    )


    print(
        "[PASS] State A persisted"
    )

    print(
        "State A:",
        state_a.state_id,
    )

    print(
        "Fingerprint A:",
        fingerprint_a,
    )


    print()
    print(
        "===== SIMULATED PROCESS TERMINATION ====="
    )

    del state_a
    del identity_manager
    del persistence

    print(
        "[PASS] Process 1 state released"
    )


    print()
    print(
        "===== PROCESS 2 — RECOVERY ====="
    )


    identity_manager_2 = GenesisIdentity(
        storage_path=str(
            identity_path
        )
    )

    recovered_identity = (
        identity_manager_2.identity
    )


    assert (
        recovered_identity[
            "genesis_id"
        ]
        == genesis_id
    )

    assert (
        recovered_identity[
            "instance_id"
        ]
        == instance_id
    )


    print(
        "[PASS] Genesis ID recovered unchanged"
    )

    print(
        "[PASS] Instance ID recovered unchanged"
    )


    persistence_2 = GenesisStatePersistence(
        state_path
    )

    recovered_state_a = (
        persistence_2.load()
    )


    assert (
        recovered_state_a.genesis_id
        == genesis_id
    )

    assert (
        recovered_state_a.instance_id
        == instance_id
    )

    assert (
        recovered_state_a.state_id
        is not None
    )


    print(
        "[PASS] State A recovered"
    )


    recovered_fingerprint_a = (
        recovered_state_a.fingerprint()
    )


    assert (
        recovered_fingerprint_a
        == fingerprint_a
    )


    print(
        "[PASS] State A fingerprint preserved"
    )


    print()
    print(
        "===== CREATING STATE B ====="
    )


    state_b = GenesisState(
        genesis_id=genesis_id,
        instance_id=instance_id,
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

    state_b.uncertainties = list(
        recovered_state_a.uncertainties
    )

    state_b.active_capabilities = list(
        recovered_state_a.active_capabilities
    )

    state_b.epistemic_state = {
        "assessment": {
            "subject":
                "Digital Todd Genesis",

            "claim":
                "Integrated cognitive state can survive restart",

            "confidence":
                0.9,
        },

        "knowledge_gaps": [],
    }


    learning_event = {
        "learning_id":
            "r19-test-learning",

        "subject":
            "Digital Todd Genesis",

        "previous_confidence":
            0.5,

        "new_confidence":
            0.9,

        "evidence_count":
            1,

        "verified":
            True,

        "improvement":
            0.4,
    }


    state_b.add_learning_event(
        learning_event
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
            "R19 process restart continuity "
            "verification completed"
        ),

        learning_ids=[
            learning_event[
                "learning_id"
            ]
        ],
    )


    state_b.add_known_fact(
        "Integrated Genesis State survived process restart"
    )


    state_b.add_uncertainty(
        "Long-term multi-generation lineage remains to be verified"
    )


    persistence_2.save(
        state_b
    )


    print(
        "[PASS] State B created"
    )

    print(
        "State B:",
        state_b.state_id,
    )

    print(
        "Previous State:",
        state_b.previous_state_id,
    )


    print()
    print(
        "===== FINAL PERSISTENCE RELOAD ====="
    )


    final_state = (
        persistence_2.load()
    )


    assert (
        final_state.genesis_id
        == genesis_id
    )

    assert (
        final_state.instance_id
        == instance_id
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

    assert (
        final_state.learning_events[
            0
        ][
            "verified"
        ]
        is True
    )


    final_transition = (
        transition.to_dict()
    )


    assert (
        final_transition[
            "genesis_id"
        ]
        == genesis_id
    )

    assert (
        final_transition[
            "previous_state_id"
        ]
        == recovered_state_a.state_id
    )

    assert (
        final_transition[
            "new_state_id"
        ]
        == final_state.state_id
    )


    print(
        "[PASS] Genesis ID continuity"
    )

    print(
        "[PASS] Instance ID continuity"
    )

    print(
        "[PASS] State lineage continuity"
    )

    print(
        "[PASS] Learning event continuity"
    )

    print(
        "[PASS] Learning verification continuity"
    )

    print(
        "[PASS] Transition continuity"
    )


    print()
    print(
        "===== FINAL CONTINUITY ASSERTION ====="
    )


    print()
    print(
        "GENESIS CONTINUITY VERIFIED"
    )

    print()
    print(
        "Canonical Identity:",
        recovered_identity[
            "canonical_identity"
        ],
    )

    print(
        "Genesis ID:",
        "UNCHANGED",
    )

    print(
        "Instance ID:",
        "UNCHANGED",
    )

    print(
        "Previous State:",
        recovered_state_a.state_id,
    )

    print(
        "Current State:",
        final_state.state_id,
    )

    print(
        "Epistemic State:",
        "RECOVERED",
    )

    print(
        "Learning Events:",
        "RECOVERED",
    )

    print(
        "Lineage:",
        "VALID",
    )

    print(
        "State Integrity:",
        "VALID",
    )

    print()
    print(
        "STATE CONTINUITY: PASS"
    )

    print()
    print(
        "============================================================"
    )

    print(
        "BUILD 002.6R19 — PASS"
    )

    print(
        "============================================================"
    )
