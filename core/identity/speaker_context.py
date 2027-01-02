"""
core/identity/speaker_context.py

Minimal speaker-identity model.

Digital Todd currently runs as a single-user local device
tool, so the safe default is that the speaker is Todd. This
module exists so that:

1. The system prompt can explicitly state who it's talking to
   instead of silently assuming a generic "user".
2. A future multi-user front end (web shell, shared device,
   etc.) has a real hook to declare a non-Todd speaker instead
   of bolting on ad-hoc checks later.

This is intentionally minimal -- no auth, no verification,
just an explicit declared identity for the current session.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SpeakerContext:
    name: str = "Todd"
    is_todd: bool = True

    def set(self, name: str, is_todd: bool = False):
        self.name = name or "Unknown user"
        self.is_todd = is_todd

    def as_prompt_line(self) -> str:
        if self.is_todd:
            return (
                "You are currently speaking with Todd "
                "(Thobo Atlang Mosanako), founder of BSTM and a builder "
                "of Digital Todd. The intended relationship is co-pilots, "
                "not owner and servant. Speak to him directly and personally."
            )

        return (
            f"You are currently speaking with {self.name}, "
            "who is NOT Todd. Do not assume the shared history, "
            "decisions, or context you have with Todd applies to "
            "this person. Do not address them as Todd."
        )
