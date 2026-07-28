from __future__ import annotations

from typing import Any


class LineageValidator:
    """
    Validates Genesis multi-instance lineage.

    Core invariants:

        1. Genesis identity remains unchanged.
        2. Successor instances have unique IDs.
        3. Successor points to its parent instance.
        4. Lineage depth increases by one.
        5. State lineage remains attached to the
           correct Genesis identity and instance.
    """

    def validate_instance_successor(
        self,
        parent: dict[str, Any],
        child: dict[str, Any],
    ) -> bool:

        if (
            parent["genesis_id"]
            != child["genesis_id"]
        ):
            return False

        if (
            parent["instance_id"]
            == child["instance_id"]
        ):
            return False

        if (
            child["parent_instance_id"]
            != parent["instance_id"]
        ):
            return False

        if (
            child["lineage_depth"]
            != parent["lineage_depth"] + 1
        ):
            return False

        return True


    def validate_state_owner(
        self,
        state: dict[str, Any],
        genesis_id: str,
        instance_id: str,
    ) -> bool:

        return (
            state.get("genesis_id")
            == genesis_id
            and
            state.get("instance_id")
            == instance_id
        )


    def validate_state_successor(
        self,
        previous_state: dict[str, Any],
        current_state: dict[str, Any],
    ) -> bool:

        if (
            previous_state["genesis_id"]
            != current_state["genesis_id"]
        ):
            return False

        if (
            current_state["previous_state_id"]
            != previous_state["state_id"]
        ):
            return False

        return True
