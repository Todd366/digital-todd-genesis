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


def test_build_002_6r20_multi_instance_lineage():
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


        # ========================================================
        # PROCESS 1 — INSTANCE A CREATION
        # ========================================================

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


        # ========================================================
        # INSTANCE A — STATE A
        # ========================================================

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


        state_a_id = (
            state_a.state_id
        )


        # ========================================================
        # PROCESS TERMINATION
        # ========================================================

        del state_a
        del persistence_a
        del identity_manager


        # ========================================================
        # PROCESS 2 — INSTANCE B SUCCESSOR
        # ========================================================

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


        # IMPORTANT:
        # GenesisIdentity recovery preserves the canonical
        # identity. It does NOT create a successor instance.
        #
        # R20 successor semantics are explicitly represented
        # by InstanceLineage.create_successor().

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


        # ========================================================
        # RECOVER STATE A
        # ========================================================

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


        assert (
            recovered_state_a.state_id
            == state_a_id
        )


        # ========================================================
        # INSTANCE B — STATE B
        # ========================================================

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


        assert (
            state_b.genesis_id
            == genesis_id
        )

        assert (
            state_b.instance_id
            == instance_b.instance_id
        )

        assert (
            state_b.previous_state_id
            == recovered_state_a.state_id
        )


        # ========================================================
        # STATE TRANSITION
        # ========================================================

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


        # ========================================================
        # FINAL STATE RECOVERY
        # ========================================================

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


        # ========================================================
        # GENESIS BEACON VERIFICATION
        # ========================================================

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
                "canonical_identity"
            ]
            == "DIGITAL-TODD-GENESIS"
        )


        # ========================================================
        # FINAL LINEAGE ASSERTIONS
        # ========================================================

        assert (
            instance_a.genesis_id
            == instance_b.genesis_id
        )

        assert (
            instance_a.instance_id
            != instance_b.instance_id
        )

        assert (
            instance_b.parent_instance_id
            == instance_a.instance_id
        )

        assert (
            instance_b.lineage_depth
            == 1
        )

        assert (
            final_state.previous_state_id
            == recovered_state_a.state_id
        )

        assert (
            transition_data[
                "new_state_id"
            ]
            == final_state.state_id
        )

        assert (
            beacon_data[
                "genesis_id"
            ]
            == genesis_id
        )
