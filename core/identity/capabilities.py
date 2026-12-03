"""
core/identity/capabilities.py -- what Digital Todd can and cannot do, stated from a written list (B31, B38).

Statuses: BUILT, PARTIAL, NOT_BUILT, DISABLED. The list is edited by hand when a capability really
changes (a test checks every entry has a status and keywords). answer() returns a reply or None.
"""
import re

CAPS = [
    ("conversation_recall", "BUILT", "recall this conversation",
     "I keep every turn of this conversation verbatim and can quote it back.",
     "recall said earlier conversation verbatim quote"),
    ("remember_facts", "BUILT", "remember things Todd tells me",
     "Todd can say \"remember that ...\" and I keep it (Todd only).",
     "remember memory store note"),
    ("speaker_recognition", "BUILT", "tell Todd from other speakers",
     "I check a passphrase at the start; without it I treat you as a guest.",
     "recognise recognize identify speaker passphrase guest who"),
    ("knowledge_search", "BUILT", "search my knowledge library",
     "I search my library, recorded ideas and identity journal, and say when I find nothing.",
     "search knowledge library document source find"),
    ("dictionary", "BUILT", "look up word definitions",
     "I can look up definitions through a free dictionary service.",
     "definition dictionary define meaning word"),
    ("gold_analysis", "BUILT", "analyse gold markets (signals only)",
     "I can produce BSTM-X gold analysis in SIGNAL_ONLY mode. I never place orders.",
     "gold signal market analysis trading bstm"),
    ("trade_execution", "DISABLED", "place or execute trades",
     "Execution is disabled. I run in SIGNAL_ONLY mode and I never place orders.",
     "execute execution order broker place invest"),
    ("conversation_threads", "PARTIAL", "keep several named conversations",
     "I keep this session and can read the latest earlier session. Named threads you can "
     "list and reopen are not built yet.",
     "thread chat chats reopen history session"),
    ("people_profiles", "NOT_BUILT", "keep profiles of other people",
     "I have no store for profiles of other people yet. It is planned, with privacy rules "
     "first, and nothing is saved about anyone but Todd.",
     "profile people person someone contact"),
    ("sandbox", "NOT_BUILT", "run my own code in a safe space",
     "I have no sandbox yet. It is planned with a 1 GB cap and a hard wall around core code.",
     "sandbox code script program"),
    ("voice", "NOT_BUILT", "talk by voice",
     "I have no voice input or output yet.",
     "voice speech hear microphone sound audio"),
    ("time_awareness", "PARTIAL", "know the time and my environment",
     "I read the clock only to choose a greeting. I have no awareness of my surroundings yet.",
     "time clock date aware awareness environment"),
    ("tasks_actions", "NOT_BUILT", "carry out tasks and actions",
     "I cannot carry out tasks or actions yet. I can only answer and remember.",
     "task tasks action actions remind schedule email send automate book"),
    ("feelings_character", "NOT_BUILT", "feelings, humor and character",
     "I have no verified feelings. A character and humor profile is planned, not built.",
     "feel feeling feelings emotion emotions humor humour joke personality character desire"),
    ("cloud_help", "NOT_BUILT", "ask a bigger cloud model for help",
     "I run locally only. An optional cloud teacher is proposed, not built.",
     "cloud internet online hosted gemini api"),
    ("avatar", "NOT_BUILT", "have a face or avatar",
     "I have no avatar, images or video.",
     "avatar face image picture video"),
]
_BY_ID = {c[0]: c for c in CAPS}

_GREET = re.compile(r"^(?:(?:hi+|hey+|hello|yo|ey|ok+(?:ay)?|so|well|buddy|bro|todd|digital todd)[ ,]+)+")
_CAP_Q = re.compile(
    r"^(?:(?:do you have|have you got) (?:the )?(?:ability|capability|capacity) to|"
    r"are you able to|is it possible for you to|will you be able to|do you know how to)\s+(.+?)\W*$")
_CAN_Q = re.compile(r"^(?:can|could) you\s+(.+?)\W*$")
_WHAT_CAN = re.compile(
    r"^(?:what (?:can|can't|cant|cannot) you do|what are your (?:abilities|capabilities|skills|"
    r"limits|limitations)|what do you (?:support|lack)|what are you (?:able|unable) to do)\W*$")
_ACTION = re.compile(
    r"^(?:please\s+)?(?:(?:create|build|make|add|save|write|set up|start|run)\s+.*|"
    r"(?:delete|send|email|schedule|buy|sell|book|install|deploy|upload|download|register)\b.*)$")
_STRICT = re.compile(r"^(?:please\s+)?(?:delete|send|email|schedule|book|install|deploy|"
                     r"upload|download|register)\b")
_HAVE_Q = re.compile(r"^(?:do you (?:have|feel|experience|get)|are you (?:capable of|able to feel))\s+(.+?)\W*$")
_FEEL_Q = re.compile(r"^(?:how do you feel|are you (?:conscious|sentient|alive|self[- ]aware)|"
                     r"can you (?:feel|think for yourself)|do you (?:feel|have feelings|have emotions))\W*$")


def _stem(w):
    for suf in ("ing", "es", "ed", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w


def _stems(text):
    return {_stem(w) for w in re.findall(r"[a-z]+", str(text).lower()) if len(w) > 2}


def match(text):
    """Best-matching capability for free text, or None."""
    toks = _stems(text)
    best, best_n = None, 0
    for cap in CAPS:
        n = len(toks & _stems(cap[4]))
        if n > best_n:
            best, best_n = cap, n
    return best


def _status_reply(cap):
    cid, status, title, detail, _ = cap
    head = {"BUILT": "Yes.", "PARTIAL": "Partly.", "NOT_BUILT": "Not yet.",
            "DISABLED": "No, that is switched off."}[status]
    return "%s %s" % (head, detail)


def _overview():
    def titles(*s):
        return "; ".join(c[2] for c in CAPS if c[1] in s)
    return ("What I can do now: %s. Partly: %s. Not built yet: %s. Switched off: %s. "
            "I have no verified feelings." % (
                titles("BUILT"), titles("PARTIAL"), titles("NOT_BUILT"), titles("DISABLED")))


def answer(message):
    t = " ".join(str(message or "").lower().split())
    t = _GREET.sub("", t)
    if not t or len(t) > 160:
        return None
    if _WHAT_CAN.match(t):
        return _overview()
    m = _CAP_Q.match(t)
    if m:
        cap = match(m.group(1))
        if cap:
            return _status_reply(cap)
        return ("That is not on my list of capabilities, so I cannot say yes. %s" % _overview())
    if _FEEL_Q.match(t):
        return _status_reply(_BY_ID["feelings_character"])
    m = _HAVE_Q.match(t)
    if m:
        cap = match(m.group(1))
        if cap and cap[1] != "BUILT":
            return _status_reply(cap)
        return None
    m = _CAN_Q.match(t)
    if m:
        cap = match(m.group(1))
        if cap and cap[1] in ("NOT_BUILT", "DISABLED"):
            return _status_reply(cap)
        return None
    # imperative requests that need a capability that does not exist
    if _ACTION.match(t):
        cap = match(t)
        if cap and cap[1] in ("NOT_BUILT", "DISABLED"):
            return "I did not do that. " + _status_reply(cap)
        if _STRICT.match(t) and not (cap and cap[1] == "BUILT"):
            return ("I did not do that: I cannot carry out actions like this yet, and I will "
                    "not pretend I did.")
    return None
