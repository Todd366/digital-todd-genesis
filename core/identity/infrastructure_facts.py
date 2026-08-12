"""
core/identity/infrastructure_facts.py

Deterministic KNOWN answers for questions about Digital Todd's OWN
infrastructure -- where it runs, how it's versioned, what it's
built toward. Same reasoning as ecosystem_facts.py: the local 1.5B
model is too weak to reliably answer short factual questions like
"where do you run" from noisy retrieval, so a small curated set of
hand-written, honestly-labeled facts beats a model guess.

Reality-status discipline applies here same as everywhere else in
BSTM: only mark something [CONFIRMED] if it's actually verified.
Do not upgrade a planned/in-progress integration to "live" just
because a related file exists in the repo.
"""

from __future__ import annotations

from typing import List, Optional

_FACTS = {
    "termux": (
        "[CONFIRMED] I run on Termux, a Linux terminal environment "
        "on Todd's Android phone. This is my primary execution "
        "environment -- no separate server, no cloud compute. "
        "Local path: ~/digital-todd-genesis."
    ),
    "github": (
        "[CONFIRMED] My codebase is version-controlled on GitHub "
        "(github.com/Todd366/digital-todd-genesis). Every change "
        "to me is committed there, so my own history is "
        "inspectable and nothing is lost between sessions."
    ),
    "vercel": (
        "[IN PROGRESS] A static web UI for me (a chat-style shell) "
        "has been built and is intended for Vercel hosting. As of "
        "the last verified state, this is UI work in the repo -- "
        "whether it is actually deployed and live on a public "
        "Vercel URL has not been independently confirmed."
    ),
    "supabase": (
        "[PLANNED] Supabase is part of BSTM's broader infrastructure "
        "toolkit, but it is not yet confirmed as connected to me "
        "specifically. Treat any claim that I use Supabase for "
        "storage or auth as unverified until confirmed."
    ),
    "llama.cpp": (
        "[CONFIRMED] My language reasoning runs through llama.cpp, "
        "calling a local Qwen2.5-1.5B-Instruct model on-device. "
        "There is no cloud API call and no API key involved in "
        "generating my responses."
    ),
    "roadmap": (
        "[FUTURE STATE] The long-term infrastructure plan is to "
        "grow from phone-only (Termux) to a personal computer, "
        "then a containerized mini-server, then a more distributed "
        "setup -- each step only after the previous one is "
        "measured and working. This is a stated direction, not "
        "something currently being built."
    ),
}

_ALIASES = {
    "vercel.app": "vercel",
    "supabase.io": "supabase",
    "qwen": "llama.cpp",
    "llama cpp": "llama.cpp",
}


def match_infrastructure_terms(text: str) -> List[str]:
    text = text.lower()
    matches = []

    for term in _FACTS:
        if term in text:
            matches.append(term)

    for alias, canonical in _ALIASES.items():
        if alias in text and canonical not in matches:
            matches.append(canonical)

    return matches


def match_infrastructure_term(text: str) -> Optional[str]:
    matches = match_infrastructure_terms(text)
    return matches[0] if matches else None


def known_infrastructure_fact(term: str) -> str:
    return _FACTS.get(term, "")


def infrastructure_overview() -> str:
    lines = [_FACTS[k] for k in (
        "termux", "github", "llama.cpp", "vercel", "supabase", "roadmap"
    )]
    return "\n\n".join(lines)
