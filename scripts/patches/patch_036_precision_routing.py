"""
Patch 036 -- precision routing.

Root causes (found by probing all 30 baseline questions through the
real engine with the model stubbed):

1. core/identity/ecosystem_facts.match_department() matched department
   names as raw substrings. The AI department's key is "ai", so any
   word containing "ai" (explain, uncertainty, certain, maintain...)
   returned Department 01 -- Q09, Q12, Q18 all got the Department 01
   canned dump instead of an answer.
   match_ecosystem_terms() had the same substring weakness ("bos" in
   "boston"/"bosses").

2. The "questions about Digital Todd itself" fast path fired on any
   text containing "what is digital todd", so relational questions
   (Q04, Q05) got the identical generic identity dump. Q23 got the
   BSTM dump for the same reason.

3. The UNCERTAINTY handler fired on any text containing the substring
   "uncertain", so "...confidence, uncertainty, and hypotheses?" (Q12)
   got "I am currently designed to preserve uncertainty..." instead of
   an answer. It was previously masked by bug 1. It is now limited to
   short, non-analytical statements using the whole word "uncertain",
   "don't know", or "not sure".

Fix: whole-word matching, department short-names require the word
"department"/"dept", and analytical questions (relationship,
difference, how does ...) skip the canned fast paths and go to the
cognitive engine with evidence. "who is digital todd" now gets the
grounded KNOWN/RECORDED/UNKNOWN answer instead of a model guess
(Q01 baseline answer was a hallucination).

Writes are incremental; each file is compile-checked and rolled back
on failure.
"""

import os
import py_compile
import sys

ROOT = os.getcwd()
ENGINE = os.path.join(ROOT, "runtime", "conversation", "engine.py")
FACTS = os.path.join(ROOT, "core", "identity", "ecosystem_facts.py")
TEST = os.path.join(ROOT, "tests", "test_routing_precision.py")

for p in (ENGINE, FACTS):
    if not os.path.isfile(p):
        sys.exit(f"FAIL: {p} not found -- run from the repo root")


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write_checked(path, new_text, original_text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(new_text)
    try:
        py_compile.compile(path, doraise=True)
    except py_compile.PyCompileError as e:
        with open(path, "w", encoding="utf-8") as f:
            f.write(original_text)
        sys.exit(f"FAIL: {path} did not compile, rolled back: {e}")


def replace_once(text, old, new, label):
    n = text.count(old)
    if n != 1:
        sys.exit(f"FAIL: anchor '{label}' found {n} times (expected 1) -- nothing written for this file")
    return text.replace(old, new)


# ---------------------------------------------------------------
# 1. ecosystem_facts.py
# ---------------------------------------------------------------

facts_orig = read(FACTS)

if "_ecosystem_boundary" in facts_orig or "mentions_department" in facts_orig:
    print("SKIP ecosystem_facts.py: already patched")
else:
    facts = facts_orig

    facts = replace_once(
        facts,
        "    text = text.lower()\n"
        "    return [term for term in _FACTS if term in text]\n",
        "    text = text.lower()\n"
        "    return [\n"
        "        term for term in _FACTS\n"
        "        if re.search(\n"
        "            r\"(?<![a-z0-9])\" + re.escape(term) + r\"(?![a-z0-9])\",\n"
        "            text,\n"
        "        )\n"
        "    ]\n",
        "match_ecosystem_terms body",
    )

    facts = replace_once(
        facts,
        "    for num, (name, _) in _DEPARTMENTS.items():\n"
        "        if name.split(\" \u2014 \")[0].split(\" & \")[0].lower() in text:\n"
        "            return num\n"
        "\n"
        "    return None\n",
        "    mentions_department = bool(\n"
        "        re.search(r\"\\b(department|dept)s?\\b\", text)\n"
        "    )\n"
        "\n"
        "    for num, (name, _) in _DEPARTMENTS.items():\n"
        "        full = name.split(\" \u2014 \")[0].lower()\n"
        "        short = full.split(\" & \")[0]\n"
        "        for candidate, needs_dept_word in (\n"
        "            (full, False),\n"
        "            (short, True),\n"
        "        ):\n"
        "            if needs_dept_word and not mentions_department:\n"
        "                continue\n"
        "            if re.search(\n"
        "                r\"(?<![a-z0-9])\" + re.escape(candidate)\n"
        "                + r\"(?![a-z0-9])\",\n"
        "                text,\n"
        "            ):\n"
        "                return num\n"
        "\n"
        "    return None\n",
        "match_department loop",
    )

    write_checked(FACTS, facts, facts_orig)
    print("OK   ecosystem_facts.py patched")


# ---------------------------------------------------------------
# 2. engine.py
# ---------------------------------------------------------------

engine_orig = read(ENGINE)

if "_is_analytical_question" in engine_orig:
    print("SKIP engine.py: already patched")
else:
    eng = engine_orig

    helper = (
        "    _ANALYTICAL_MARKERS = (\n"
        "        \"relationship\", \"difference\", \"between\", \"versus\",\n"
        "        \" vs \", \"compare\", \"how does\", \"how do \", \"why does\",\n"
        "        \"why is\", \"what would\", \"what evidence\", \"what claims\",\n"
        "    )\n"
        "\n"
        "    def _is_analytical_question(self, text: str) -> bool:\n"
        "        # Relational / analytical questions need reasoning over\n"
        "        # evidence, not a canned fact dump. They skip the\n"
        "        # deterministic fast paths and go to the cognitive engine.\n"
        "        padded = \" \" + text.lower() + \" \"\n"
        "        return any(m in padded for m in self._ANALYTICAL_MARKERS)\n"
        "\n"
        "    def _speaker_is_todd(self) -> bool:\n"
    )

    eng = replace_once(
        eng,
        "    def _speaker_is_todd(self) -> bool:\n",
        helper,
        "_speaker_is_todd anchor",
    )

    eng = replace_once(
        eng,
        "        if (\n"
        "            \"what is digital todd\" in text\n"
        "            or \"what's digital todd\" in text\n",
        "        if not self._is_analytical_question(text) and (\n"
        "            \"what is digital todd\" in text\n"
        "            or \"what's digital todd\" in text\n"
        "            or \"who is digital todd\" in text\n"
        "            or \"who's digital todd\" in text\n",
        "digital todd identity block",
    )

    eng = replace_once(
        eng,
        "        if department and is_question:\n",
        "        if (\n"
        "            department\n"
        "            and is_question\n"
        "            and not self._is_analytical_question(text)\n"
        "        ):\n",
        "department branch",
    )

    eng = replace_once(
        eng,
        "        if ecosystem_terms and is_question:\n",
        "        if (\n"
        "            ecosystem_terms\n"
        "            and is_question\n"
        "            and not self._is_analytical_question(text)\n"
        "        ):\n",
        "ecosystem branch",
    )

    eng = replace_once(
        eng,
        "        if (\n"
        "            \"uncertain\" in text\n"
        "            or \"don't know\" in text\n"
        "            or \"not sure\" in text\n"
        "        ):\n",
        "        if (\n"
        "            (\n"
        "                re.search(r\"\\buncertain\\b\", text)\n"
        "                or \"don't know\" in text\n"
        "                or \"not sure\" in text\n"
        "            )\n"
        "            and len(text.split()) <= 12\n"
        "            and not self._is_analytical_question(text)\n"
        "        ):\n",
        "uncertainty branch",
    )

    write_checked(ENGINE, eng, engine_orig)
    print("OK   engine.py patched")


# ---------------------------------------------------------------
# 3. regression tests
# ---------------------------------------------------------------

TEST_BODY = r'''# Regression tests for patch 036 -- precision routing.
# Real failures from the Sep 13 baseline: Q09/Q12/Q18 returned the
# Department 01 dump ("ai" matched inside explain/uncertainty);
# Q04/Q05 returned the same generic identity dump for different
# relational questions.

import sys
import unittest

sys.path.insert(0, ".")

from core.identity.ecosystem_facts import (
    match_department,
    match_ecosystem_terms,
)
from runtime.conversation import engine as engine_module

MODEL = "<<MODEL PATH>>"


class ProbeEngine(engine_module.ConversationEngine):
    # Model and memory writes stubbed: tests exercise routing only.
    def cognitive_response(self, message):
        return MODEL

    def trading_response(self, message):
        return "<<TRADING>>"

    def remember_turn(self, *args, **kwargs):
        pass

    def remember_conversation(self, *args, **kwargs):
        pass


class TestMatchersAreWholeWord(unittest.TestCase):

    def test_ai_inside_words_is_not_department_01(self):
        for text in (
            "explain how this works",
            "what is the role of uncertainty",
            "maintain the system",
            "explain the trading approach",
        ):
            self.assertIsNone(match_department(text), text)

    def test_real_department_requests_still_match(self):
        self.assertEqual(match_department("what is department 01?"), "01")
        self.assertEqual(match_department("tell me about dept 4"), "04")
        self.assertEqual(
            match_department("what is the ai department?"), "01"
        )
        self.assertEqual(
            match_department("what is trading automation?"), "02"
        )

    def test_bare_generic_word_without_department_word_is_not_matched(self):
        self.assertIsNone(match_department("what is finance?"))
        self.assertIsNone(match_department("what is research?"))

    def test_ecosystem_terms_are_whole_word(self):
        self.assertEqual(match_ecosystem_terms("what is boston"), [])
        self.assertIn("bstm", match_ecosystem_terms("what is bstm?"))
        self.assertIn("bstm-x", match_ecosystem_terms("what is bstm-x?"))
        self.assertIn("elos", match_ecosystem_terms("explain elos"))


class TestRoutingPrecision(unittest.TestCase):

    def setUp(self):
        self.engine = ProbeEngine(speaker_name="Todd", is_todd=True)

    def route(self, question):
        answer = self.engine._answer_impl(question)
        return "MODEL" if answer == MODEL else "CANNED"

    def test_relational_questions_go_to_the_model_not_a_canned_dump(self):
        for q in (
            "What is Digital Todd's relationship to the Todd Profile?",
            "What is Digital Todd's relationship to the underlying language model?",
            "What is the relationship between Todd, BSTM, and Digital Todd?",
            "What is the role of intent, concepts, entities, confidence, uncertainty, and hypotheses?",
        ):
            self.assertEqual(self.route(q), "MODEL", q)

    def test_explain_questions_no_longer_return_department_01(self):
        for q in (
            "Does Digital Todd automatically create new executable abilities from every conversation? Explain.",
            'Does the phrase "self-evolving digital entity" completely describe the implementation? Explain.',
        ):
            answer = self.engine._answer_impl(q)
            self.assertNotIn("Department 01", answer, q)

    def test_plain_identity_and_ecosystem_questions_stay_grounded(self):
        for q in (
            "What is Digital Todd?",
            "Who is Digital Todd?",
            "What is BSTM?",
            "What is department 02?",
        ):
            self.assertEqual(self.route(q), "CANNED", q)

    def test_short_uncertainty_statements_keep_the_designed_reply(self):
        for q in ("I am not sure about this", "I don't know"):
            answer = self.engine._answer_impl(q)
            self.assertIn("preserve uncertainty", answer, q)

    def test_who_is_digital_todd_gets_grounded_answer(self):
        answer = self.engine._answer_impl(
            "Who is Digital Todd according to the code itself?"
        )
        self.assertIn("UNKNOWN", answer)


if __name__ == "__main__":
    unittest.main()
'''

if os.path.isfile(TEST):
    print("SKIP tests/test_routing_precision.py: already exists")
else:
    with open(TEST, "w", encoding="utf-8") as f:
        f.write(TEST_BODY)
    py_compile.compile(TEST, doraise=True)
    print("OK   tests/test_routing_precision.py written")

print("PATCH 036 APPLIED")
