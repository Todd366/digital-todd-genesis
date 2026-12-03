"""
core/conversation/routing.py -- decides, before anything is printed, whether a message is a
question about recorded material (recall) or conversation (chat).

recall: answer from the library / ideas / journal and show where it came from.
chat:   answer through the model with the conversation history; the library is only quiet
        background and is never dumped, listed or cited (Todd, 2026-11-24).
decide() is deterministic and returns the reasons, which are kept as the turn's reasoning notes.
"""
import re

_RECALL = re.compile(
    r"\b(?:what do you (?:know|remember)|do you (?:know|remember)|"
    r"what did (?:i|we|you) (?:say|tell|decide|discuss|write|record|mention)|"
    r"what have i (?:told|said)|did i (?:say|mention|tell)|according to|"
    r"(?:in|from) (?:the|my|your) (?:document|doc|library|journal|notes|file|files|"
    r"autobiography|paper|blueprint|model|ideas)|"
    r"what does (?:the|my|your) .{0,40}\bsay\b|"
    r"search (?:the |my |your )?(?:library|knowledge|memory|journal|notes|ideas)|"
    r"look (?:it |that )?up|what is recorded|show (?:me )?(?:the )?sources)\b")
_CHAT = re.compile(
    r"\b(?:you|your|yours|we|us|our|let'?s|should|would|could|think|feel|opinion|believe|"
    r"suggest|advice|idea|ideas|plan|help me|imagine|pretend|story|joke|talk about|"
    r"what if|maybe|i want|i need|i wish|i hope|i am|i'?m|i think|i feel|my)\b")
_LOOKUP = re.compile(
    r"^(?:what(?:'s| is| are| was| were)|who(?:'s| is| are| was)|where|when|which|"
    r"tell me about|explain|define|describe|show me|find|list|look for)\b")
_OPINION = re.compile(
    r"\b(?:you|your|we|us|our|let'?s|should|think|feel|opinion|believe|suggest|advice|plan|"
    r"imagine|pretend|what if|maybe)\b")


def decide(message, pack):
    """pack: evidence_first.Pack (or None). Returns {"route", "reasons", "coverage"}."""
    text = " ".join(str(message or "").lower().split())
    terms = list(getattr(pack, "terms", []) or [])
    items = list(getattr(pack, "items", []) or [])
    unmatched = list(getattr(pack, "unmatched", []) or [])
    matched = len(terms) - len(unmatched)
    coverage = (1.0 - len(unmatched) / len(terms)) if terms else 1.0
    info = "library: %d match(es), %d of %d key words found" % (len(items), matched, len(terms))
    if _RECALL.search(text):
        return {"route": "recall", "coverage": coverage,
                "reasons": ["you asked about recorded material", info]}
    if items and coverage >= 0.75 and matched >= 2 and not _CHAT.search(text):
        return {"route": "recall", "coverage": coverage,
                "reasons": ["my library covers your key words", info]}
    if getattr(pack, "phrase_item", None) is not None:
        return {"route": "recall", "coverage": coverage,
                "reasons": ["I recognise your own earlier phrase", info]}
    if _LOOKUP.match(text) and not _OPINION.search(text):
        return {"route": "recall", "coverage": coverage,
                "reasons": ["this is a factual lookup, so I check what is recorded", info]}
    if _CHAT.search(text):
        return {"route": "chat", "coverage": coverage,
                "reasons": ["this is conversation, not a lookup", info]}
    return {"route": "chat", "coverage": coverage,
            "reasons": ["no strong library match, so I treat it as conversation", info]}
