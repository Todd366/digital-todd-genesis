# Regression tests for patch 036 -- precision routing.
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
