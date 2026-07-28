"""
Human-readable Cognitive OS status.
"""

from __future__ import annotations

from .health import health_snapshot
from .kernel import CognitiveKernel


def format_status(kernel: CognitiveKernel) -> str:
    health = health_snapshot(kernel)

    lines = [
        "============================================================",
        "DIGITAL TODD GENESIS",
        "COGNITIVE OS STATUS",
        "============================================================",
        f"System:           {health['system']}",
        f"Status:           {health['status'].upper()}",
        f"Version:          {health['version']}",
        f"Current Mode:     {health['mode']}",
        f"Previous Mode:    {health['previous_mode'] or 'none'}",
        f"Events Processed: {health['events_processed']}",
        "============================================================",
    ]

    return "\n".join(lines)
