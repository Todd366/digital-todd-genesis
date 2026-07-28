"""
Genesis State Integration Layer.

R19 integrates:

    Identity
        ->
    Cognitive State
        ->
    Epistemic State
        ->
    Learning Events
        ->
    Persistent State
        ->
    Lineage

The goal is continuity verification across process termination
and restart.
"""

from .genesis_state import GenesisState

__all__ = [
    "GenesisState",
]
