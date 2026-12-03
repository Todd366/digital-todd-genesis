"""
core/conversation/reply_policy.py -- what Digital Todd says when it has no grounded answer (B33, B39).

Internal reason codes and notes (guard decisions, "not supported by my sources") are never
shown. Weak matches are not dumped as if they were an answer.
"""
from core.precision import evidence_first as _pf


def non_answer(pack, reason="", message=""):
    if pack is not None and getattr(pack, "items", None) and pack.coverage >= 0.6:
        return _pf.extractive_reply(pack)
    return (
        "I don't have a reliable answer to that, so I won't guess. "
        "What I could find doesn't match your question well enough to show. "
        "To get an unverified answer from the local model alone, start your "
        "message with \"model:\". To teach me something, say \"remember that ...\"."
    )
