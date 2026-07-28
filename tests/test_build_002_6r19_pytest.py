from pathlib import Path
import tempfile

from core.identity.genesis_identity import GenesisIdentity
from core.genesis_state.genesis_state import GenesisState
from core.genesis_state.persistence import GenesisStatePersistence


def test_build_002_6r19_continuity():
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

        identity_manager = GenesisIdentity(
            storage_path=str(identity_path)
        )

        identity = identity_manager.identity

        genesis_id = identity["genesis_id"]
        instance_id = identity["instance_id"]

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
                    "subject": "Digital Todd Genesis",
                    "claim": (
                        "Integrated cognitive state can "
                        "survive restart"
                    ),
                    "confidence": 0.5,
                },
                "knowledge_gaps": [
                    "Restart continuity not yet verified"
                ],
            }
        )

        persistence = GenesisStatePersistence(
            state_path
        )

        persistence.save(state_a)

        fingerprint_a = state_a.fingerprint()

        del state_a
        del identity_manager
        del persistence

        identity_manager_2 = GenesisIdentity(
            storage_path=str(identity_path)
        )

        recovered_identity = (
            identity_manager_2.identity
        )

        assert (
            recovered_identity["genesis_id"]
            == genesis_id
        )

        assert (
            recovered_identity["instance_id"]
            == instance_id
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

        recovered_fingerprint_a = (
            recovered_state_a.fingerprint()
        )

        assert (
            recovered_fingerprint_a
            == fingerprint_a
        )
