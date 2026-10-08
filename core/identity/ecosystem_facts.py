"""
core/identity/ecosystem_facts.py

Deterministic KNOWN answers for foundational BSTM ecosystem
terms (BSTM itself, ELOS, BOS, and the flagship platforms).

Same reasoning as the Todd identity handler: the local 1.5B
model is too weak to reliably pick the right evidence out of
retrieval results for short, generic questions like "what is
bstm". For foundational terms, a short accurate hand-written
fact beats a model guess built from noisy retrieval.

This is intentionally a small, curated set -- it is not a
general knowledge base. Anything not in here should still fall
through to the normal cognitive/model pipeline, which does use
real retrieval evidence when it's available.
"""

from __future__ import annotations

import re
from typing import List, Optional

# Longer/more specific keys are matched first so "bstm-x" and
# "bos" don't get swallowed by the plain "bstm" entry.
_FACTS = {
    "bstm-x": (
        "BSTM-X is BSTM's trading technology ecosystem "
        "(Department 02, Trading Automation) -- a trading "
        "platform, trading engine/bot, and market analysis "
        "pipeline built by BSTM."
    ),
    "elos": (
        "ELOS (Evolutionary Learning Operating System) is "
        "BSTM's intelligence engine. It captures real-world "
        "activity, detects patterns, and generates "
        "recommendations that feed back into BSTM's "
        "departments."
    ),
    "thobocoin": (
        "THoBoCoin (THB) is BSTM's planned digital economy "
        "layer -- infrastructure for value exchange across "
        "the ecosystem. As of the last update Todd shared, "
        "this is in development, not fully live."
    ),
    "flowledger": (
        "FlowLedger is BSTM's financial and accounting "
        "platform (Department 17, Finance & Accounting), "
        "providing financial visibility for businesses."
    ),
    "cablink": (
        "CabLink is BSTM's smart transportation platform "
        "(Department 16), a taxi platform with THoBoCoin "
        "rewards, built as a Progressive Web App."
    ),
    "bos": (
        "BOS (BSTM Operating System) is a planned future "
        "operating layer meant to coordinate ecosystem "
        "activity, missions, identity, and progression for "
        "entrepreneurs. As of the last update Todd shared, "
        "BOS is a design blueprint -- not a built or deployed "
        "system yet."
    ),
    "bstm": (
        "BSTM (Botswana Smart Tech Makers) is Todd's "
        "technology ecosystem -- 30 independent departments "
        "(AI, trading, web development, finance, and more) "
        "that operate independently while sharing intelligence "
        "through ELOS. BSTM is CIPA-registered in Botswana."
    ),
}


def match_ecosystem_terms(text: str) -> List[str]:
    """
    Returns ALL matching foundational terms found in the text,
    in the same specificity order as _FACTS (so "bstm-x" is
    reported separately from a bare "bstm" match, etc.). Lets
    a single message asking about several terms get answered
    for all of them, not just the first.
    """
    text = text.lower()
    return [
        term for term in _FACTS
        if re.search(
            r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])",
            text,
        )
    ]


def match_ecosystem_term(text: str) -> Optional[str]:
    matches = match_ecosystem_terms(text)
    return matches[0] if matches else None


def known_fact(term: str) -> str:
    return _FACTS.get(term, "")


_DEPARTMENTS = {
    "01": ("AI & Machine Learning", "Develops intelligent systems powering the ecosystem, including the ELOS Intelligence Engine and agent architectures."),
    "02": ("Trading Automation", "Professional algorithmic trading technology, including the BSTM-X platform, trading indicators, and trading bots."),
    "03": ("VPN & Network Security", "Digital privacy and cybersecurity."),
    "04": ("Web Development", "Professional website development for BSTM and client businesses."),
    "05": ("Mobile Application Development", "Cross-platform mobile applications."),
    "06": ("System Integration & API", "Connects every BSTM platform via APIs, authentication, and data synchronization."),
    "07": ("Data Science & Analytics", "Business intelligence, dashboards, and decision support."),
    "08": ("Blockchain & Cryptocurrency", "Digital economy infrastructure, including THoBoCoin and wallet infrastructure."),
    "09": ("Graphic Design & Branding", "Visual identity, logos, and brand assets."),
    "10": ("Content Creation & Copywriting", "Knowledge production, including books and documentation."),
    "11": ("Social Media Management", "Audience growth and community building across Facebook, LinkedIn, WhatsApp, and TikTok."),
    "12": ("Digital Marketing & Advertising", "Business growth through marketing campaigns and advertising systems."),
    "13": ("BSTM Tutorial Center", "Education technology."),
    "14": ("Private Security", "Security technology and applications."),
    "15": ("Music Department", "Music production and publishing."),
    "16": ("CabLink Transportation", "Smart transportation, including a taxi platform with THoBoCoin rewards."),
    "17": ("Finance & Accounting", "Financial intelligence, including the FlowLedger platform."),
    "18": ("Marketplace & E-Commerce", "Digital commerce and vendor platforms."),
    "19": ("Research & Development", "Innovation and experiments."),
    "20": ("Healthcare Information & Wellness", "Digital healthcare."),
    "21": ("Nutrition & Health Products", "Health innovation."),
    "22": ("Micro Farming & Urban Agriculture", "Agricultural innovation."),
    "23": ("Sustainability & Environment", "Green technology."),
    "24": ("Human Resources & Talent Development", "People development."),
    "25": ("Project Management Office", "Execution and coordination, including the BSTM 100 Trials program."),
    "26": ("Legal & Compliance", "Governance and protection; BSTM is CIPA-registered."),
    "27": ("G.I.N — Global Intelligence Network", "Strategic intelligence."),
    "28": ("BSTM Clothing Brand", "Fashion and merchandise."),
    "29": ("Spiritual Guidance & Consciousness", "Human development."),
    "30": ("BHD — Black Hole Drive", "Advanced technology research."),
}


def match_department(text: str) -> Optional[str]:
    """
    Matches "department 04", "department4", "dept 4", or a
    direct department name mention. Returns the two-digit
    department number, or None.
    """
    text = text.lower()

    m = re.search(r"department\s*0*(\d{1,2})\b", text)
    if not m:
        m = re.search(r"dept\.?\s*0*(\d{1,2})\b", text)

    if m:
        num = m.group(1).zfill(2)
        if num in _DEPARTMENTS:
            return num

    mentions_department = bool(
        re.search(r"\b(department|dept)s?\b", text)
    )

    for num, (name, _) in _DEPARTMENTS.items():
        full = name.split(" — ")[0].lower()
        short = full.split(" & ")[0]
        for candidate, needs_dept_word in (
            (full, False),
            (short, True),
        ):
            if needs_dept_word and not mentions_department:
                continue
            if re.search(
                r"(?<![a-z0-9])" + re.escape(candidate)
                + r"(?![a-z0-9])",
                text,
            ):
                return num

    return None


def known_department_fact(number: str) -> str:
    if number not in _DEPARTMENTS:
        return ""
    name, description = _DEPARTMENTS[number]
    return f"Department {number} — {name}. {description}"
