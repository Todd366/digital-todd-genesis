"""
core/conversation/continuations.py -- bare follow-ups resolved against the previous exchange (B32).

"why", "how", "justify yourself" -> explain the previous answer from the thread record;
"do it", "proceed", "continue" -> say what they refer to and what is actually possible.
No model, no retrieval, nothing invented: only the ThreadMemory record and the capability list.
"""
import re

_MAX_LEN = 40
_LEAD = r"(?:(?:ok+(?:ay)?|so|well|yes|yeah|but)[ ,]*)?"
_WHY = re.compile(
    r"^" + _LEAD + r"(?:why|why so|why is that|why though|how come|how so|how|what do you mean|"
    r"justify (?:yourself|that|it|this)|explain (?:that|it|yourself|why)|elaborate|"
    r"are you sure|really|prove it)\W*$")
_DO = re.compile(
    r"^" + _LEAD + r"(?:do it|do that|go ahead|proceed|go on|carry on|continue|"
    r"just do it|run it|make it so|start|begin)\W*$")


def _clip(text, n):
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "\u2026"


def classify(message):
    t = " ".join(str(message or "").lower().split())
    if not t or len(t) > _MAX_LEN:
        return None
    if _WHY.match(t):
        return "why"
    if _DO.match(t):
        return "do_it"
    return None


def _route_note(route):
    route = route or ""
    if route.startswith("act:"):
        return "That was a plain conversational reply: no model and no sources were used."
    if route == "recall":
        return "I read that straight from the verbatim record of this conversation."
    if route == "capability":
        return "That came from my written list of what I can and cannot do."
    if route == "continuation":
        return "That was my answer to a short follow-up, built from the conversation record."
    return ("That went through my normal pipeline: my sources and, where needed, the "
            "local model. I did not keep a separate reasoning record, so I cannot give "
            "you a deeper \"why\" than that.")


def answer(message, thread):
    act = classify(message)
    if act is None or thread is None:
        return None
    last = None
    for turn in reversed(thread.substantive()):
        route = turn.get("route") or ""
        if route.startswith("act:") or route == "continuation":
            continue
        last = turn
        break
    if last is None:
        if act == "why":
            return None
        return "There is nothing earlier in this conversation for me to continue."
    if act == "why":
        notes = last.get("notes") or []
        how = ("What I did: %s." % "; ".join(notes)) if notes else _route_note(last.get("route"))
        return ("You asked: \"%s\". I answered: \"%s\". %s" % (
            _clip(last["user"], 100), _clip(last["assistant"], 160), how))
    return ("By that, do you mean: \"%s\"? I cannot carry out actions yet (task execution is "
            "not built), so I will not claim I did anything. If you meant something else, "
            "say it in full." % _clip(last["user"], 100))
