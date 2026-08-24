"""
core/knowledge/external/dictionary.py

Real, free, public dictionary lookup via dictionaryapi.dev -- no
API key, no cost, no signup. Fails soft if the request fails for
any reason (network down, timeout, malformed response).
"""

from __future__ import annotations

import json
import re
import urllib.request
import urllib.error
from typing import Optional

_API_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
_TIMEOUT = 6


def _extract_word(text: str) -> Optional[str]:

    text = text.lower().strip()

    match = re.search(r"define\s+([a-z\-']+)", text)
    if match:
        return match.group(1)

    match = re.search(
        r"what does\s+([a-z\-']+)\s+mean", text
    )
    if match:
        return match.group(1)

    match = re.search(
        r"meaning of\s+([a-z\-']+)", text
    )
    if match:
        return match.group(1)

    return None


def is_definition_question(text: str) -> bool:
    return _extract_word(text) is not None


def lookup(text: str) -> Optional[str]:

    word = _extract_word(text)

    if not word:
        return None

    try:

        request = urllib.request.Request(
            _API_URL.format(word=word),
            headers={"User-Agent": "digital-todd-genesis"},
        )

        with urllib.request.urlopen(
            request, timeout=_TIMEOUT
        ) as response:

            data = json.loads(
                response.read().decode("utf-8")
            )

        if not data or not isinstance(data, list):
            return None

        entry = data[0]
        meanings = entry.get("meanings", [])

        if not meanings:
            return None

        lines = [f"[dictionaryapi.dev] {word}:"]

        for meaning in meanings[:2]:

            part_of_speech = meaning.get(
                "partOfSpeech", ""
            )

            definitions = meaning.get("definitions", [])

            if not definitions:
                continue

            first_def = definitions[0].get(
                "definition", ""
            )

            lines.append(
                f"({part_of_speech}) {first_def}"
            )

        return "\n".join(lines) if len(lines) > 1 else None

    except urllib.error.HTTPError as e:

        if e.code == 404:
            return (
                f"I checked dictionaryapi.dev but couldn't "
                f"find a definition for '{word}'."
            )

        return None

    except Exception:
        return None
