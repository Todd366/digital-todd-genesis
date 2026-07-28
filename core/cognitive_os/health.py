"""
Basic health reporting for the Cognitive OS.
"""

from __future__ import annotations

from typing import Any

from .kernel import CognitiveKernel


def health_snapshot(kernel: CognitiveKernel) -> dict[str, Any]:
    snapshot = kernel.snapshot()

    return {
        "system": "Digital Todd Genesis Cognitive OS",
        "status": "operational",
        "version": snapshot.version,
        "mode": snapshot.mode,
        "previous_mode": snapshot.previous_mode,
        "events_processed": snapshot.events_processed,
    }
