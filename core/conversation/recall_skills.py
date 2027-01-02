"""
core/conversation/recall_skills.py -- deterministic answers about the conversation itself.

answer_recall(message, thread) returns a reply string, or None when the message is not a
question about the conversation. No model, no retrieval: the reply is built from the
ThreadMemory record, so it cannot forget or invent. Only short messages are considered,
so ordinary questions that merely contain these words are not hijacked.
"""
import re

_MAX_LEN = 110
_STOP = set("""a an the about we you i me my our your did do does said say talk talked
discuss discussed discussing earlier before ever already this that it of and to in on
for with at was were is are what when how why""".split())

_P_LAST_REPLY = re.compile(
    r"^(?:ok(?:ay)?[ ,]*|wait[ ,]*|hey[ ,]*|so[ ,]*|sorry[ ,]*)?"
    r"(?:what (?:did|was) you(?: just)? (?:say|said|mean)|what was that"
    r"|say that again|repeat (?:that|yourself|what you (?:just )?said)"
    r"|(?:can|could) you (?:repeat|say) (?:that|it)(?: again)?"
    r"|what did you just tell me)\W*$")
_P_LAST_Q = re.compile(
    r"^(?:ok(?:ay)?[ ,]*|wait[ ,]*|hey[ ,]*|so[ ,]*)?"
    r"(?:what did i (?:just )?(?:say|ask|type|write)"
    r"|what (?:was|is) my (?:last|previous|latest) (?:question|message)"
    r"|what was my question)\W*$")
_P_RECAP = re.compile(
    r"^(?:ok(?:ay)?[ ,]*|so[ ,]*)?"
    r"(?:what (?:were|are) we (?:talking|speaking|chatting|discussing)(?: about)?"
    r"|where (?:were|are) we|recap(?: please)?"
    r"|(?:summari[sz]e|sum up) (?:our|this|the) (?:conversation|chat|talk|discussion)(?: so far)?"
    r"|what have we (?:covered|discussed|talked about)(?: so far)?"
    r"|what (?:was|is) this (?:conversation|chat) about)\W*$")
_P_ABOUT = re.compile(
    r"^(?:what did (you|i) (?:say|tell you|tell me|ask)|did (?:we|you|i) "
    r"(?:ever )?(?:talk|speak|discuss|mention|say)(?: anything)?) about (.+?)\W*$")
_P_LAST_TIME = re.compile(
    r"(?:what did we (?:talk|speak|chat|discuss)(?: about)? (?:last time|before|previously|yesterday)"
    r"|what (?:was|were) we (?:talking|discussing)(?: about)? (?:last time|last session|before)"
    r"|(?:summari[sz]e|recap) (?:our )?(?:last|previous) (?:session|conversation|chat))")


def _clip(text, n):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _topic_terms(raw):
    words = re.findall(r"[a-z0-9][a-z0-9'\-]*", raw.lower())
    return [w for w in words if w not in _STOP and len(w) > 2]


def answer_recall(message, thread, allow_previous=True):
    text = " ".join(str(message or "").lower().split())
    if not text or len(text) > _MAX_LEN or thread is None:
        return None

    if _P_LAST_TIME.search(text):
        if not allow_previous:
            return ("I only share earlier sessions with Todd, so I can't "
                    "tell you what was discussed before.")
        rows, name = thread.previous_session_turns(limit=6)
        if not rows:
            return ("I have no earlier session on record, so I can't tell you "
                    "what we talked about last time.")
        lines = ["Last recorded session (%s), its last %d exchange(s):" % (name, len(rows))]
        for i, t in enumerate(rows, 1):
            lines.append("%d. You: %s" % (i, _clip(t.get("user", ""), 100)))
            lines.append("   Me: %s" % _clip(t.get("assistant", ""), 140))
        return "\n".join(lines)

    if _P_LAST_REPLY.match(text):
        t = thread.last()
        if t is None:
            return "I haven't said anything yet in this conversation."
        return "Here is exactly what I said last:\n" + t["assistant"]

    if _P_LAST_Q.match(text):
        t = thread.last()
        if t is None:
            return "You haven't asked me anything yet in this conversation."
        return "Your last message to me was:\n" + t["user"]

    if _P_RECAP.match(text):
        turns = thread.substantive()
        if not turns:
            return "We haven't said anything yet in this conversation."
        shown = turns[-6:]
        lines = ["This conversation so far (%d exchange(s)%s):" % (
            len(turns), ", last %d shown" % len(shown) if len(turns) > len(shown) else "")]
        for t in shown:
            lines.append("%d. You: %s" % (thread.number_of(t), _clip(t["user"], 100)))
            lines.append("   Me: %s" % _clip(t["assistant"], 140))
        return "\n".join(lines)

    m = _P_ABOUT.match(text)
    if m:
        terms = _topic_terms(m.group(2))
        if not terms:
            return None
        if not allow_previous:
            return ("I only share earlier sessions with Todd, so I can't "
                    "search another thread for that topic.")
        hits = thread.find(terms, limit=3)
        label = " ".join(terms)
        if not hits:
            if allow_previous:
                cross = thread.search_other_sessions(terms, limit=3)
                if cross:
                    lines = ["About \"%s\" in other recorded threads:" % label]
                    for hit in cross:
                        lines.append(
                            "#%s You: %s" %
                            (hit["session_id"], _clip(hit["user"], 140))
                        )
                        lines.append(
                            "   Me: %s" % _clip(hit["assistant"], 200)
                        )
                    return "\n".join(lines)
            return ("I don't have anything about \"%s\" in this conversation "
                    "or in another thread I may read." % label)
        lines = ["About \"%s\" in this conversation:" % label]
        for t in hits:
            lines.append("#%d You: %s" % (thread.number_of(t), _clip(t["user"], 140)))
            lines.append("   Me: %s" % _clip(t["assistant"], 200))
        return "\n".join(lines)

    return None
