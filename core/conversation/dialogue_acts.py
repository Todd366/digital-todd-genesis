"""
core/conversation/dialogue_acts.py -- deterministic handling of conversational acts (B24).

Greetings, small talk, thanks, acknowledgements, feedback about Digital Todd, behaviour
instructions and source-citation preferences are not retrieval queries. They are answered
here without the model and without the evidence pipeline. classify() returns an act name or
None; build_reply() returns (text, effects). effects is a dict the engine applies:
  {"pref": (key, value), "journal": (kind, text)}
Replies only claim what the system really does (a preference is saved, feedback is logged);
anything not built yet is said plainly.
"""
import re

_MAX_LEN = 140

# ---- greeting / small talk -------------------------------------------------
_GREET_TRIGGER = re.compile(
    r"\b(h+i+y*a*|h+e+y+a*|h+e+l+o+|y+o+h*|y+oo+|e+y+|e+yy+|s+u+p+|wassup|whatsup|howzit|"
    r"hola|sawubona|dumela|greetings|good (?:morning|afternoon|evening|day)|"
    r"how (?:are|r) (?:you|u)|how(?:'s| is) it going|what(?:'s| is| s)? up|"
    r"long time no (?:talk|see|speak))\b")
_STATUS = re.compile(
    r"(been up to|what(?:'s| is| s)? new|how (?:are|r) (?:you|u)|how have you been|"
    r"how(?:'s| is) it going|you doing|how you doing|what(?:'s| is| s)? up)")
_GREET_VOCAB = set("""hi hey hello yo yoh yoo ey eyy sup wassup whatsup howzit dumela
greetings good morning afternoon evening day buddy bro man mate friend digital todd there
again how are you u r doing is it going long time no talk speak see what have been up to
currently now lately today so and please s whats""".split())
_GREET_WORD = re.compile(
    r"(?:h+i+y*a*|h+e+y+a*|h+e+l+o+|y+o+h*|e+y+|s+u+p+|wassup|whatsup|howzit|dumela|hola|sawubona)")
_REPEAT = re.compile(r"(.)\1{2,}")

# ---- thanks / ack ----------------------------------------------------------
_THANKS = re.compile(
    r"^(?:ok(?:ay)?[ ,]*)?(?:thanks?|thank you|thx|cheers|ke a leboga|"
    r"much appreciated|appreciate it)(?: (?:a lot|so much|buddy|man|todd))*\W*$")
_ACK = re.compile(
    r"^(?:(?:ok+(?:ay)?|alright|yeah|yes|so)[ ,]*)?(?:ok+(?:ay)?|cool|alright|all right|nice|"
    r"great|fine|got it|understood|sounds good|sweet|noted|good|yes|yeah|yep|yup|right|"
    r"correct|exactly|true|perfect|excellent|awesome|hmm+|mm+|mhm+|interesting|i see|"
    r"makes sense|fair enough|good job|well done|great job|that'?s good|nice one)"
    r"(?: (?:buddy|man|todd|then|one))?\W*$")

# ---- time / date / command help --------------------------------------------
_TIME = re.compile(
    r"^(?:what(?:'s| is| s)? (?:the )?time|what time (?:is it|do we have)"
    r"|tell me the time|current time)\W*$")
_DATE = re.compile(
    r"^(?:what(?:'s| is| s)? (?:the )?(?:date|day)|what day (?:is it|of the week)"
    r"|tell me (?:the )?date|current date|what(?:'s| is| s)? today"
    r"|what is today(?:'s)? date)\W*$")
_HELP = re.compile(
    r"^(?:help|commands?|what can i (?:ask|say|do)"
    r"|how (?:do i|can i) use you|show (?:me )?(?:your )?(?:commands?|capabilities|options))\W*$")

# ---- source-citation preference --------------------------------------------
_HIDE_SOURCES = re.compile(
    r"(?:\b(?:stop|don'?t|do not|dont|no need (?:to|for)|no more|quit|enough)\b.*"
    r"\b(?:refer\w*|cit\w+|show\w*|mention\w*|list\w*|giv\w+|quot\w*|print\w*)\b.*"
    r"\b(?:sources?|citations?|references?)\b)"
    r"|\b(?:hide|remove|drop|skip) (?:the |your |my )?(?:sources?|citations?|references?)\b"
    r"|\bno sources\b")
_SHOW_SOURCES = re.compile(
    r"\b(?:show|cite|list|give|include|display|use)\b.*\b(?:sources?|citations?|references?)\b"
    r"(?: again)?|\bstart (?:citing|showing) (?:sources?|references?)\b")

# ---- feedback --------------------------------------------------------------
_INTERROGATIVE = re.compile(
    r"^(?:what|how|why|when|who|which|where|is|are|does|do|did|can|could|will|would|"
    r"tell me|explain|describe|summari[sz]e|show me)\b")
_BEHAVE = re.compile(
    r"\b(?:behave|behaving|act|acting)\b.*\b(?:different\w*|better|properly|normal\w*|"
    r"wrong\w*|strange\w*|weird\w*)\b|\bbe (?:different|better)\b")
_FORGET = re.compile(
    r"\b(?:you (?:keep |always |just |still )?(?:forget|forgot|forgetting)|"
    r"you(?:'re| are) not (?:remembering|listening)|you don'?t (?:remember|listen))\b")
_NEGATIVE = re.compile(
    r"\b(?:you|your|you're|youre|that|that's|thats|this|it|it's|its)\b.*"
    r"\b(?:poor|bad|terrible|useless|stupid|dumb|weak|wrong|awful|rubbish|nonsense|"
    r"not (?:precise|right|correct|good|helpful|accurate|working|making sense)|"
    r"isn'?t (?:precise|right|correct|good|helpful|accurate|working)|"
    r"doesn'?t make sense|not what i asked|unprofessional|annoying|frustrating)\b")


def _norm(message):
    text = " ".join(str(message or "").lower().split())
    return _REPEAT.sub(r"\1\1", text)


def _greet_word(w):
    return w in _GREET_VOCAB or bool(_GREET_WORD.fullmatch(w))


def _is_pure_greeting(text):
    if not _GREET_TRIGGER.search(text):
        return False
    words = [w.strip("'") for w in re.findall(r"[a-z']+", text)]
    words = [w for w in words if w != ""]
    return bool(words) and all(_greet_word(w) for w in words)


def classify(message):
    """Return an act name, or None when the message is an ordinary question/instruction."""
    text = _norm(message)
    if not text or len(text) > _MAX_LEN:
        return None
    if _TIME.search(text):
        return "time"
    if _DATE.search(text):
        return "date"
    if _HELP.search(text):
        return "help"
    if _HIDE_SOURCES.search(text):
        return "pref_hide_sources"
    if _SHOW_SOURCES.search(text) and not _INTERROGATIVE.match(text):
        return "pref_show_sources"
    if _THANKS.match(text):
        return "thanks"
    if _ACK.match(text):
        return "ack"
    if _FORGET.search(text) and not _INTERROGATIVE.match(text):
        return "feedback_forgetting"
    if _BEHAVE.search(text) and not _INTERROGATIVE.match(text):
        return "behave_different"
    if _NEGATIVE.search(text) and not _INTERROGATIVE.match(text):
        return "feedback_negative"
    if _is_pure_greeting(text):
        return "status" if _STATUS.search(text) else "greeting"
    return None


def _clip(text, n):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _salutation(message):
    t = _norm(message)
    for part, label in (("morning", "Good morning"), ("afternoon", "Good afternoon"),
                        ("evening", "Good evening")):
        if "good " + part in t:
            return label
    return "Hey"


def build_reply(act, ctx):
    """ctx: name, is_todd, message, thread, journal_stats (dict|None), last_assistant (str)."""
    name = ctx.get("name") or ("Todd" if ctx.get("is_todd") else "there")
    is_todd = bool(ctx.get("is_todd"))
    msg = ctx.get("message", "")
    effects = {}

    if act in ("time", "date"):
        from datetime import datetime
        now = datetime.now().astimezone()
        if act == "time":
            return "The local time is %s %s." % (
                now.strftime("%H:%M"),
                now.strftime("%Z") or "with no timezone name",
            ), effects
        return "The local date is %s." % now.strftime("%A, %d %B %Y"), effects

    if act == "help":
        return (
            "I can answer greetings and this chat's status without the model, "
            "recall exact conversation turns, remember Todd-approved facts, "
            "search the knowledge library, explain capabilities, analyse gold "
            "in SIGNAL_ONLY mode, run a co-pilot sync, track approved work, save "
            "your focus and quiet "
            "topics, keep Todd-approved people profiles, store unverified sandbox "
            "thoughts, and keep sources on or off. I do not execute external tasks. "
            "Try \"what did you say\", \"who am I to you\", \"what can you do\", "
            "\"search the library for ...\", \"my work\", or \"what is the time\"."
        ), effects

    if act == "pref_hide_sources":
        effects["pref"] = ("show_sources", False)
        if is_todd:
            effects["journal"] = ("preference",
                                  "Todd asked me to stop listing sources in my replies "
                                  "unless he asks for them.")
        return ("Understood. I'll stop listing sources unless you ask. "
                "Say \"show sources\" to turn them back on."), effects

    if act == "pref_show_sources":
        effects["pref"] = ("show_sources", True)
        if is_todd:
            effects["journal"] = ("preference",
                                  "Todd asked me to list sources in my replies again.")
        return "Done. I'll list my sources again.", effects

    if act == "thanks":
        return "You're welcome.", effects

    if act == "ack":
        return "Okay.", effects

    if act in ("feedback_negative", "behave_different", "feedback_forgetting"):
        if is_todd:
            effects["journal"] = ("correction", "Todd's feedback: " + _clip(msg, 200))
        last = str(ctx.get("last_assistant") or "")
        if act == "feedback_forgetting":
            return ("Fair. I now keep this whole conversation verbatim. Ask \"what were we "
                    "talking about\" or \"what did you say\" and I'll show it from the "
                    "record. I've logged your feedback."
                    if is_todd else
                    "Fair. I keep this whole conversation verbatim. Ask \"what were we "
                    "talking about\" and I'll show it."), effects
        lead = ("You're right, that wasn't a real answer: I dumped sources instead of "
                "talking to you. " if last.startswith("From my sources") else
                "Understood. ")
        tail = ("I've logged your feedback. What exactly do you want different? Right now "
                "I can switch source listings on or off; other style changes are not "
                "built yet, and I'll tell you when I can't do something."
                if is_todd else
                "What exactly do you want different? Right now I can only switch source "
                "listings on or off.")
        return lead + tail, effects

    if act in ("greeting", "status"):
        salute = _salutation(msg)
        if not is_todd:
            return ("%s %s. I'm Digital Todd, Todd's assistant. "
                    "How can I help you?" % (salute, name)), effects
        parts = ["%s, %s." % (salute, name)]
        if act == "status":
            parts.append(
                "I'm running fine as a chat process. No background cycle runs "
                "between sessions. "
                "My saved preferences and work queue persist on this device."
            )
            stats = ctx.get("journal_stats") or {}
            if stats.get("entries"):
                parts.append("On record: %d sessions and %d journal entries." % (
                    stats.get("sessions", 0), stats["entries"]))
        thread = ctx.get("thread")
        rows, when = ([], None)
        if thread is not None:
            try:
                rows, when = thread.previous_session_turns(limit=1)
            except Exception:
                rows, when = [], None
        if rows:
            parts.append("Last session (%s) ended on: \"%s\"." % (
                when[:8] if when else "earlier", _clip(rows[-1].get("user", ""), 80)))
        parts.append("What are we working on?")
        return " ".join(parts), effects

    return "", effects
