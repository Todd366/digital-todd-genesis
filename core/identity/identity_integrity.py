from __future__ import annotations

from pathlib import Path
from core.paths import dt_path


class IdentityIntegrity:

    REQUIRED_FILES = [

        "data/identity/genesis_identity.json",

        "docs/constitution/digital_todd_constitution_v0.1.md",

        "genesis_manifest.json",

    ]


    def audit(self):

        results = []

        for file in self.REQUIRED_FILES:

            path = Path(dt_path(file))

            results.append({

                "file":
                    file,

                "exists":
                    path.exists(),

                "status":
                    "PRESENT"
                    if path.exists()
                    else "MISSING",

            })


        passed = sum(
            1
            for item in results
            if item["exists"]
        )

        return {

            "total_required":
                len(results),

            "present":
                passed,

            "missing":
                len(results) - passed,

            "integrity":
                round(
                    passed / len(results) * 100,
                    2
                ),

            "files":
                results,

        }
