from __future__ import annotations

import re
from typing import List, Optional

from core.cognitive_ledger import CognitiveLedger
from core.cognitive_state import CognitiveStateStore


class ConversationEngine:

    def __init__(self):

        self.ledger = CognitiveLedger(
            "data/cognitive_ledger/runtime_ledger.jsonl"
        )

        self.states = CognitiveStateStore(
            "data/cognitive_state/states.jsonl"
        )

        self.history: List[str] = []


    def remember_conversation(
        self,
        message: str
    ):

        self.history.append(message)

        if len(self.history) > 20:

            self.history = self.history[-20:]


    def extract_subject(
        self,
        message: str
    ) -> Optional[str]:

        text = message.lower()

        known_subjects = []

        for entry in self.ledger.all_entries():

            if entry.subject:

                known_subjects.append(
                    entry.subject
                )

            if entry.context:

                known_subjects.append(
                    entry.context
                )


        for subject in known_subjects:

            if subject.lower() in text:

                return subject


        for state in self.states.all_states():

            if (
                state.subject
                and state.subject.lower() in text
            ):

                return state.subject


        return None


    def search_memory(
        self,
        message: str
    ):

        words = set(
            re.findall(
                r"\b[a-zA-Z0-9]+\b",
                message.lower()
            )
        )

        results = []

        for entry in self.ledger.all_entries():

            content_words = set(
                re.findall(
                    r"\b[a-zA-Z0-9]+\b",
                    entry.content.lower()
                )
            )

            overlap = words.intersection(
                content_words
            )

            if overlap:

                results.append(
                    (
                        len(overlap),
                        entry
                    )
                )


        results.sort(
            key=lambda x: x[0],
            reverse=True
        )

        return [
            entry
            for _, entry in results[:10]
        ]


    def search_states(
        self,
        message: str
    ):

        subject = self.extract_subject(
            message
        )

        if subject:

            state = self.states.latest_for(
                subject
            )

            if state:

                return [state]


        return []


    def answer(
        self,
        message: str
    ):

        self.remember_conversation(
            message
        )

        text = message.lower().strip()


        # --------------------------------
        # GREETINGS
        # --------------------------------

        if text in {
            "hi",
            "hello",
            "hey",
            "hey digital todd",
            "hello digital todd",
        }:

            return (
                "Hello Todd. "
                "I'm here. "
                "What would you like to explore?"
            )


        # --------------------------------
        # MEMORY QUESTIONS
        # --------------------------------

        if (
            "what do you know" in text
            or "what do you remember" in text
            or "tell me about" in text
        ):

            states = self.search_states(
                message
            )

            memories = self.search_memory(
                message
            )

            if states:

                state = states[0]

                response = (
                    f"Based on my current cognitive state "
                    f"for {state.subject}, I understand that:\n\n"
                    f"{state.current_understanding}\n\n"
                    f"Epistemic status: "
                    f"{state.epistemic_status}\n"
                )

                if state.confidence is not None:

                    response += (
                        f"Confidence: "
                        f"{state.confidence:.2f}\n"
                    )

                if state.unresolved_questions:

                    response += (
                        "\nUnresolved questions:\n"
                    )

                    for question in (
                        state.unresolved_questions
                    ):

                        response += (
                            f"- {question}\n"
                        )

                return response


            if memories:

                response = (
                    "Here is what I currently "
                    "have in memory:\n\n"
                )

                for entry in memories[:5]:

                    response += (
                        f"- {entry.content}\n"
                    )

                return response


            return (
                "I don't currently have enough "
                "memory to answer that confidently."
            )


        # --------------------------------
        # WHY QUESTIONS
        # --------------------------------

        if text.startswith("why"):

            memories = self.search_memory(
                message
            )

            states = self.search_states(
                message
            )

            if states:

                state = states[0]

                return (
                    f"My current understanding is:\n\n"
                    f"{state.current_understanding}\n\n"
                    f"But I should distinguish "
                    f"between what I know and what "
                    f"I infer.\n\n"
                    f"My confidence is "
                    f"{state.confidence}.\n\n"
                    f"I would need additional evidence "
                    f"to explain the causal relationship "
                    f"with high confidence."
                )


            if memories:

                return (
                    "I found related memories, "
                    "but I do not yet have enough "
                    "reasoning capability to establish "
                    "a reliable causal explanation.\n\n"
                    "Relevant memory:\n"
                    + "\n".join(
                        f"- {e.content}"
                        for e in memories[:3]
                    )
                )


        # --------------------------------
        # UNCERTAINTY
        # --------------------------------

        if (
            "uncertain" in text
            or "don't know" in text
            or "not sure" in text
        ):

            return (
                "I am currently designed to preserve "
                "uncertainty rather than invent an answer.\n\n"
                "If I don't have enough evidence, "
                "I should say so."
            )


        # --------------------------------
        # FALLBACK MEMORY SEARCH
        # --------------------------------

        memories = self.search_memory(
            message
        )

        if memories:

            response = (
                "I found related information "
                "in my memory.\n\n"
            )

            for entry in memories[:3]:

                response += (
                    f"- {entry.content}\n"
                )

            response += (
                "\nI don't yet have a full "
                "language reasoning model, so "
                "I cannot reliably synthesize "
                "a deeper answer yet."
            )

            return response


        return (
            "I don't have enough information "
            "in my current memory to answer that.\n\n"
            "You can teach me about it, and "
            "I'll record the information."
        )
