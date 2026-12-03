"""
core/conversation/output_guard.py -- checks local-model text before it reaches Todd (B30, B31).

check(response, message) returns "" when the text may be used, or a short reason code when it
must be thrown away: speaker labels (role-play / invented dialogue), claiming to be Todd or the
founder, invented first-person life ("I've been thinking about it a lot lately"), truncated
text, or an echo of the user's own message. The caller never shows the reason to Todd.
"""
import re

_LABEL = re.compile(r"(?im)^\s*(?:you|todd|digital todd|user|human|assistant|me)\s*:")
_IDENTITY = re.compile(
    r"(?i)\b(?:i am|i'm|im|my name is)\s+(?:thobo(?:\s+atlang)?(?:\s+mosanako)?|todd(?!['\u2019]s))\b"
    r"|\bi\s+(?:founded|created|started|built)\s+bstm\b"
    r"|\bi(?:'m| am)\s+(?:the\s+)?(?:founder|creator)\s+of\b")
_EXPERIENCE = re.compile(
    r"(?i)\bi(?:'ve| have)\s+been\s+(?:thinking|wondering|reflecting|pondering)\b"
    r"|\btrying to wrap my head\b")
_TRUNCATED = re.compile(r"\w\.\.\.\w|\.\.\.\s*$|\u2026\s*$")


def _words(text):
    return re.findall(r"[a-z0-9']+", str(text or "").lower())


def check(response, message=""):
    text = str(response or "").strip()
    if not text:
        return ""
    if _LABEL.search(text):
        return "speaker_label"
    if _IDENTITY.search(text):
        return "identity_claim"
    if _EXPERIENCE.search(text):
        return "invented_experience"
    if _TRUNCATED.search(text):
        return "truncated"
    m, r = _words(message), _words(text)
    if len(m) >= 3 and len(r) <= len(m) * 2 + 4:
        joined_r, joined_m = " ".join(r), " ".join(m)
        if joined_m in joined_r:
            return "echo"
    return ""
