from __future__ import annotations

from typing import Optional

from .entries import CognitiveEntry


def create_revision(
    previous: CognitiveEntry,
    new_content: str,
    entry_type: Optional[str] = None,
) -> CognitiveEntry:
    """
    Creates a new cognitive state while preserving the previous state.

    This is deliberately append-oriented:
    revision does not erase history.
    """

    return CognitiveEntry(
        entry_type=entry_type or previous.entry_type,
        content=new_content,
        subject=previous.subject,
        context=previous.context,
        source_type=previous.source_type,
        source_reference=previous.source_reference,
        confidence=previous.confidence,
        status="revised",
        evidence=list(previous.evidence),
        relationships=list(previous.relationships),
        previous_entry_id=previous.entry_id,
        metadata={
            **previous.metadata,
            "revision_of": previous.entry_id,
        },
    )
