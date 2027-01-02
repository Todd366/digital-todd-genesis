"""
core/precision/evidence_first.py

Todd's precision sequence, made executable:

    his words -> search the relevant sources -> recover the established
    meaning -> compare with current context -> respond to the actual request

Nothing here generates language. It only decides what the evidence
supports, so the engine never answers from filler:

  - key_terms(): the words in Todd's message that carry meaning
  - build_pack(): search every available source for those words and keep
    only items that really contain them (with a sentence-bounded excerpt)
  - unknown_reply(): "UNKNOWN stays UNKNOWN" -- says what was searched
    and what was not found, instead of guessing
  - extractive_reply(): answer straight from the sources when the model
    is down or its answer is not supported
  - is_grounded(): check a model answer against the evidence pack
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List

STOPWORDS = frozenset(
    """a about above after again all also am an and any are as at be
    because been before being below between both but by can could did do
    does doing down during each few for from further had has have having
    he her here hers him his how i if in into is it its just me more most
    my no nor not now of off on once only or other our out over own same
    she should so some such than that the their them then there these
    they this those through to too under until up very was we were what
    when where which while who whom why will with would you your yours
    tell show give say said please let know think want need like get got
    make made ok okay yes no hello hey thanks thank todd digital genesis
    yourself myself something anything everything lets dont cant about
    really maybe much many tell talk explain describe right now today
    again still also even ever never always
    summarise summarize summarising summarizing sentence sentences
    difference differences decide decides deciding explains explained
    describes described one brief briefly quickly quick short simple
    list lists listing compare compares compared comparing contrast
    contrasts contrasted contrasting first second third fourth
    final finally solely solely""".split()
)

# neutral words in a model answer (do not count for or against grounding)
COMMON = frozenset(
    """help helps use used using provide provides provided work works
    working system systems based thing things way ways make makes made
    able ability allow allows include includes including part parts new
    good great well better best important main key different see seen
    see found find finding look looking look try trying time times need
    needs needed come comes going go goes take takes give gives given
    understand understanding information data process processes help
    here there yes sure happy glad assist assistance today ask asking
    question questions answer answers possible likely currently
    currently recorded record records source sources""".split()
)

SHORT_OK = frozenset({"ai", "ml", "pc", "id", "os"})

_TOKEN = re.compile(r"[a-z0-9][a-z0-9\-']*")
_DIAGRAM = re.compile("[\u2190-\u21ff\u2500-\u25ff\u2600-\u27bf]")


_LEAD = re.compile(r"^[\s\-#*>=_|]+")
_NUMBERED = re.compile(r"\b\d{1,2}\.\s+[A-Z(]")


def clean(text: str) -> str:
    """Strip diagram/box characters and leading markdown markers."""
    flat = re.sub(r"\s+", " ", _DIAGRAM.sub(" ", text or "")).strip()
    return _LEAD.sub("", flat)


def substantive(text: str, minimum: int = 6) -> bool:
    """A real sentence-like excerpt, not a heading or a diagram."""
    if len(_NUMBERED.findall(text or "")) >= 3:
        return False  # a numbered list of names, not a sentence
    words = [t for t in tokens(text) if sum(c.isalpha() for c in t) >= 3]
    return len(words) >= minimum


def tokens(text: str) -> List[str]:
    out = []
    for t in _TOKEN.findall((text or "").lower()):
        t = t.strip("-'")
        if t.endswith("'s"):
            t = t[:-2]
        if t:
            out.append(t)
    return out


def stem(word: str) -> str:
    w = word
    for suffix in ("ences", "ence"):
        base = w[:-len(suffix)]
        if len(base) >= 3 and base.endswith("fer"):
            return base
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def key_terms(message: str) -> List[str]:
    seen, out = set(), []
    for t in tokens(message):
        if t in STOPWORDS:
            continue
        if len(t) < 3 and t not in SHORT_OK:
            continue
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def expand_followup(message: str, previous_user: str = "",
                    previous_assistant: str = "") -> str:
    """Add only enough prior context to make a bare follow-up searchable."""
    text = " ".join(str(message or "").lower().split())
    if not text:
        return text
    followup = re.match(
        r"^(?:and\b|but\b|so\b|why\b|how\b|what about\b|"
        r"what does that\b|what does this\b|which one\b|"
        r"the second\b|the first\b|that\b|this\b|it\b)",
        text,
    )
    if not followup:
        return text
    prior_terms = key_terms(previous_user)
    if not prior_terms:
        prior_terms = key_terms(previous_assistant)
    if not prior_terms:
        return text
    own_terms = key_terms(text)
    additions = [term for term in prior_terms if term not in own_terms][:5]
    return " ".join([text] + additions).strip()


@dataclass
class Item:
    source: str
    label: str
    text: str
    matched: List[str]
    score: float


@dataclass
class Pack:
    terms: List[str] = field(default_factory=list)
    items: List[Item] = field(default_factory=list)
    unmatched: List[str] = field(default_factory=list)
    phrase: str = ""
    phrase_item: "Item" = None

    @property
    def coverage(self) -> float:
        if not self.terms:
            return 1.0
        return 1.0 - len(self.unmatched) / len(self.terms)


def snippet_for(content: str, matched: Iterable[str], width: int = 280) -> str:
    text = clean(content)
    if not text:
        return ""
    low = text.lower()
    pos = -1
    for m in matched:
        p = low.find(m.lower())
        if p == -1:
            p = low.find(stem(m.lower()))
        if p != -1 and (pos == -1 or p < pos):
            pos = p
    if pos == -1:
        pos = 0
    start = 0
    for mark in (". ", "! ", "? ", ": "):
        k = text.rfind(mark, 0, pos)
        if k != -1 and k + 2 > start:
            start = k + 2
    if pos - start > 160:
        start = max(start, text.rfind(" ", 0, pos - 120) + 1)
    chunk = _LEAD.sub("", text[start:])
    if len(chunk) <= width:
        return chunk
    cut = chunk[:width]
    end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    if end >= width // 2:
        return cut[: end + 1]
    return cut[: cut.rfind(" ")].rstrip(",;:") + "..."


def _candidate(item) -> Dict[str, str]:
    """Normalise a library/workspace evidence dict or an extra source."""
    if not isinstance(item, dict):
        return {}
    content = item.get("content") or item.get("text") or ""
    if not isinstance(content, str) or not content.strip():
        return {}
    label = item.get("label")
    if not label:
        fname = item.get("filename")
        label = f"library:{fname}" if fname else (
            f"{item.get('source', 'evidence')}"
        )
    return {
        "source": str(item.get("source", "evidence")),
        "label": str(label),
        "content": content,
    }


def build_pack(message: str, evidence: Iterable, extra: Iterable = (),
               max_items: int = 4) -> Pack:
    terms = key_terms(message)
    pack = Pack(terms=terms)
    if not terms:
        return pack

    msg_tokens = tokens(message)
    phrase = " ".join(msg_tokens) if 3 <= len(msg_tokens) <= 7 else ""
    msg_norm = re.sub(r"\s+", " ", (message or "").lower()).strip()
    term_stems = {t: stem(t) for t in terms}
    found: List[Item] = []
    seen_text = set()

    for raw in list(evidence or []) + list(extra or []):
        cand = _candidate(raw)
        if not cand:
            continue
        cand["content"] = clean(cand["content"])
        norm = cand["content"].lower()
        if norm == msg_norm or norm in seen_text:
            continue
        if phrase and pack.phrase_item is None and (
            " " + phrase + " "
        ) in (" " + " ".join(tokens(cand["content"])) + " "):
            pack.phrase = phrase
            pack.phrase_item = Item(
                source=cand["source"],
                label=cand["label"],
                text=snippet_for(cand["content"], terms, width=520),
                matched=list(terms),
                score=1.0,
            )
        stems = {stem(t) for t in tokens(cand["content"])}
        matched = [t for t in terms if term_stems[t] in stems]
        if not matched:
            continue
        score = len(matched) / len(terms)
        if not (len(terms) == 1 or score >= 0.34 or len(matched) >= 2):
            continue
        _snip = snippet_for(cand["content"], matched)
        if cand["source"] in ("profile", "journal"):
            # Todd's own remembered statements are often short ("my favourite colour is teal"):
            # the length filter is for library headings and diagrams, not for them (B46).
            if len(tokens(_snip)) < 2:
                continue
        elif not substantive(_snip):
            continue
        seen_text.add(norm)
        found.append(
            Item(
                source=cand["source"],
                label=cand["label"],
                text=_snip,
                matched=matched,
                score=score,
            )
        )

    def rank(item: Item) -> float:
        text_norm = " ".join(tokens(item.text))
        phrase_bonus = 0.0
        if len(terms) > 1:
            phrase = " ".join(terms)
            if phrase in text_norm:
                phrase_bonus = 0.35
        density = len(item.matched) / max(1, len(tokens(item.text)))
        return item.score + phrase_bonus + min(density, 0.25)

    found.sort(key=rank, reverse=True)
    pack.items = found[:max_items]
    covered = {t for i in pack.items for t in i.matched}
    pack.unmatched = [t for t in terms if t not in covered]
    return pack


def provenance_line(pack: Pack) -> str:
    labels: List[str] = []
    for i in pack.items:
        if i.label not in labels:
            labels.append(i.label)
    return "Sources: " + ", ".join(labels[:4]) if labels else ""


def unknown_reply(pack: Pack, searched: List[str]) -> str:
    said = ", ".join("\u201c" + t + "\u201d" for t in pack.terms[:4])
    return (
        f"I have nothing recorded about {said}. "
        f"I searched: {', '.join(searched)}.\n"
        "If you tell me what it means, say \"remember that ...\" and I "
        "will keep it. To get an unverified answer from the local model "
        "alone, start your message with \"model:\"."
    )


def extractive_reply(pack: Pack, note: str = "") -> str:
    own = bool(pack.items) and all(i.source in ("profile", "journal") for i in pack.items[:3])
    lines = ["You told me:" if own else "From my sources:"]
    for i in pack.items[:3]:
        lines.append(f"- [{i.label}] {i.text}")
    if pack.unmatched:
        lines.append(
            "Not found in my sources: " + ", ".join(pack.unmatched[:4]) + "."
        )
    if note:
        lines.append(f"({note})")
    return "\n".join(lines)


def plain_reply(pack: Pack) -> str:
    """Reply without source scaffolding (used when Todd turned source listings off)."""
    if pack.items and pack.coverage >= 0.5:
        return pack.items[0].text
    return "I don't have a solid answer to that yet."


def phrase_reply(pack: Pack) -> str:
    i = pack.phrase_item
    return (
        f"Recovered from [{i.label}]:\n{i.text}\n\n"
        f"That is how my sources use \u201c{pack.phrase}\u201d. I will "
        "not guess beyond it. If you want me to act on it, tell me the "
        "scope: which systems or documents."
    )


def model_down_reply(why: str) -> str:
    why = (why or "no response").strip().splitlines()[0][:120]
    return (
        f"My local model did not answer ({why}), so I cannot chat freely "
        "right now. I can still answer from recorded knowledge: ask about "
        "BSTM, BSTM-X, a department, or something you told me to remember."
    )


def is_grounded(answer: str, pack: Pack, message: str,
                threshold: float = 0.35) -> bool:
    allowed = set()
    for i in pack.items:
        allowed.update(stem(t) for t in tokens(i.text))
    allowed.update(stem(t) for t in tokens(message))
    words = [
        stem(t) for t in tokens(answer)
        if len(t) >= 4 and t not in STOPWORDS and t not in COMMON
    ]
    if not words:
        return True
    hit = sum(1 for w in words if w in allowed)
    return hit / len(words) >= threshold
