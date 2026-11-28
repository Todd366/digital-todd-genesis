from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from core.identity.genesis_identity import (
    GenesisIdentity
)

from core.identity.identity_integrity import (
    IdentityIntegrity
)

from runtime.portal.data_portal import (
    DataPortal
)

from runtime.self_dialogue.debate import (
    SelfDialogue
)
from core.paths import dt_path


class AutonomousCycle:


    def __init__(self):

        self.identity = GenesisIdentity()

        self.integrity = IdentityIntegrity()

        self.portal = DataPortal()

        self.cycle_dir = Path(
            dt_path("data/learning_cycles")
        )

        self.cycle_dir.mkdir(
            parents=True,
            exist_ok=True
        )


    def run(self):

        timestamp = datetime.now(
            timezone.utc
        ).isoformat()


        print()
        print(
            "=========================================="
        )

        print(
            "DIGITAL TODD AUTONOMOUS COGNITIVE CYCLE"
        )

        print(
            "=========================================="
        )


        # -------------------------------------
        # IDENTITY
        # -------------------------------------

        print()

        print(
            "[1] IDENTITY"
        )

        identity = self.identity.describe()

        print(
            "System:",
            identity["system"]
        )

        print(
            "Instance:",
            identity["instance_id"]
        )

        print(
            "Origin:",
            identity["origin"]
        )


        # -------------------------------------
        # INTEGRITY
        # -------------------------------------

        print()

        print(
            "[2] IDENTITY INTEGRITY"
        )

        integrity = self.integrity.audit()

        print(
            "Integrity:",
            str(
                integrity["integrity"]
            )
            + "%"
        )


        # -------------------------------------
        # OBSERVE
        # -------------------------------------

        print()

        print(
            "[3] OBSERVE"
        )

        files = self.portal.scan()

        print(
            "Discoverable files:",
            len(files)
        )


        self.portal.save_scan(
            files
        )


        # -------------------------------------
        # SELF-DIALOGUE
        # -------------------------------------

        print()

        print(
            "[4] SELF-DIALOGUE"
        )


        if files:

            observation = (

                f"The current repository "
                f"contains {len(files)} "
                f"discoverable knowledge "
                f"and source files."

            )

        else:

            observation = (

                "No discoverable knowledge "
                "files were found."

            )


        dialogue = SelfDialogue()


        proposer = dialogue.proposer(
            observation
        )

        print()

        print(
            "PROPOSER:"
        )

        print(
            proposer.content
        )


        critic = dialogue.critic(
            observation
        )

        print()

        print(
            "CRITIC:"
        )

        print(
            critic.content
        )


        evidence = dialogue.evidence_check(
            len(files)
        )

        print()

        print(
            "EVIDENCE:"
        )

        print(
            evidence.content
        )


        synthesis = dialogue.synthesize(

            observation,

            len(files)

        )

        print()

        print(
            "SYNTHESIZER:"
        )

        print(
            synthesis.content
        )


        # -------------------------------------
        # SAVE CYCLE
        # -------------------------------------

        cycle_record = {

            "timestamp":
                timestamp,

            "identity":
                identity,

            "integrity":
                integrity,

            "observations":
                {

                    "files_discovered":
                        len(files)

                },

            "self_dialogue":
                dialogue.export(),

        }


        output = (

            self.cycle_dir

            /

            (
                "cycle_"

                +

                datetime.now(
                    timezone.utc
                ).strftime(
                    "%Y%m%d_%H%M%S_%f"
                )

                +

                ".json"
            )

        )


        with output.open(

            "w",

            encoding="utf-8"

        ) as f:

            json.dump(

                cycle_record,

                f,

                indent=2,

                ensure_ascii=False

            )


        print()

        print(
            "=========================================="
        )

        print(
            "COGNITIVE CYCLE COMPLETE"
        )

        print(
            "Cycle record:",
            output
        )

        print(
            "=========================================="
        )


        return cycle_record
