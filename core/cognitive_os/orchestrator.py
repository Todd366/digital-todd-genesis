"""
Digital Todd Cognitive Orchestrator v0.7

Coordinates:

PERCEPTION
INTERPRETATION
MEMORY
CONCEPT EXTRACTION
KNOWLEDGE
REASONING
PREDICTION
UNCERTAINTY
REFLECTION
RESPONSE
LEARNING
SELF-MODEL UPDATE
PERSISTENCE
"""

import re
import uuid
from datetime import datetime, timezone

from core.memory.persistent_memory import (
    PersistentMemory
)

from core.self_model.persistent_self_model import (
    PersistentSelfModel
)

from core.cognitive_state.manager import (
    CognitiveStateManager
)


class CognitiveOrchestrator:

    def __init__(self):

        self.memory = (
            PersistentMemory()
        )

        self.self_model = (
            PersistentSelfModel()
        )

        self.state = (
            CognitiveStateManager()
        )

    def timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def perceive(
        self,
        text
    ):

        return {

            "text":
                text,

            "tokens":
                text.split(),

            "length":
                len(text)
        }

    def interpret(
        self,
        perception
    ):

        text = (
            perception[
                "text"
            ]
            .lower()
        )

        if "?" in text:

            intent = "question"

        elif any(
            word in text
            for word in [
                "build",
                "create",
                "make",
                "develop",
                "want"
            ]
        ):

            intent = "goal_or_creation"

        elif any(
            word in text
            for word in [
                "remember",
                "recall",
                "forget"
            ]
        ):

            intent = "memory"

        else:

            intent = "statement"

        return {

            "intent":
                intent,

            "original_text":
                perception[
                    "text"
                ]
        }

    def extract_concepts(
        self,
        text
    ):

        stopwords = {

            "the",
            "a",
            "an",
            "is",
            "are",
            "am",
            "i",
            "you",
            "we",
            "to",
            "of",
            "and",
            "or",
            "in",
            "on",
            "for",
            "that",
            "this",
            "can",
            "do",
            "what",
            "how",
            "why"
        }

        words = re.findall(
            r"[A-Za-z0-9_'-]+",
            text
        )

        concepts = []

        for word in words:

            clean = (
                word
                .lower()
                .strip()
            )

            if (
                len(clean) > 3
                and clean not in stopwords
                and clean not in concepts
            ):

                concepts.append(
                    clean
                )

        return concepts

    def recall(
        self,
        text
    ):

        return self.memory.search_episodes(
            text
        )

    def calculate_confidence(
        self,
        interpretation,
        memories,
        concepts
    ):

        confidence = 0.2

        if interpretation[
            "intent"
        ]:

            confidence += 0.15

        if concepts:

            confidence += 0.15

        if memories:

            best = max(
                memory.get(
                    "retrieval_score",
                    0
                )
                for memory in memories
            )

            confidence += (
                0.35
                * best
            )

        return min(
            round(
                confidence,
                3
            ),
            0.95
        )

    def reason(
        self,
        interpretation,
        memories,
        concepts
    ):

        confidence = (
            self.calculate_confidence(
                interpretation,
                memories,
                concepts
            )
        )

        uncertainty = round(
            1.0 - confidence,
            3
        )

        if memories:

            basis = (
                "Prior episodic experience "
                "was retrieved."
            )

        elif concepts:

            basis = (
                "The input contains identifiable "
                "concepts, but prior experience "
                "is limited."
            )

        else:

            basis = (
                "Insufficient internal evidence."
            )

        return {

            "basis":
                basis,

            "confidence":
                confidence,

            "uncertainty":
                uncertainty,

            "evidence_count":
                len(memories),

            "concept_count":
                len(concepts)
        }

    def predict(
        self,
        interpretation,
        concepts
    ):

        if interpretation[
            "intent"
        ] == "goal_or_creation":

            prediction = (
                "The user is likely expressing "
                "a goal or desired capability."
            )

        elif interpretation[
            "intent"
        ] == "question":

            prediction = (
                "The user is likely seeking "
                "information or reasoning."
            )

        else:

            prediction = (
                "The user is likely providing "
                "context or information."
            )

        return {

            "prediction":
                prediction,

            "concepts":
                concepts
        }

    def reflect(
        self,
        reasoning,
        memories
    ):

        return {

            "known":
                reasoning[
                    "confidence"
                ] >= 0.6,

            "uncertain":
                reasoning[
                    "uncertainty"
                ] >= 0.4,

            "needs_more_information":
                reasoning[
                    "confidence"
                ] < 0.6,

            "memory_support":
                len(memories)
        }

    def respond(
        self,
        interpretation,
        reasoning,
        reflection,
        concepts
    ):

        intent = (
            interpretation[
                "intent"
            ]
        )

        confidence = (
            reasoning[
                "confidence"
            ]
        )

        if intent == "goal_or_creation":

            return (
                "I understand that you are "
                "expressing a goal or creation "
                "intent. I have identified the "
                f"concepts {concepts} and stored "
                "this experience for future "
                "reasoning. My current confidence "
                f"in my interpretation is "
                f"{confidence:.0%}."
            )

        if intent == "question":

            if reflection[
                "needs_more_information"
            ]:

                return (
                    "I understand your question, "
                    "but my internal knowledge is "
                    "still limited. I have identified "
                    f"the concepts {concepts}, but "
                    "I need more evidence or learning "
                    "before I can confidently answer."
                )

            return (
                "I have processed your question "
                "using my current memory and "
                f"knowledge. My interpretation "
                f"confidence is {confidence:.0%}."
            )

        return (
            "I have received and recorded your "
            f"input. I identified the concepts "
            f"{concepts}. My current interpretation "
            f"confidence is {confidence:.0%}."
        )

    def learn(
        self,
        text,
        interpretation,
        concepts,
        response,
        reasoning
    ):

        for concept in concepts:

            self.memory.add_concept(
                concept,
                concept_type="observed",
                source="user_input"
            )

        if (
            interpretation[
                "intent"
            ]
            == "goal_or_creation"
            and len(concepts) >= 2
        ):

            self.memory.add_relationship(
                concepts[0],
                "associated_with",
                concepts[1],
                confidence=0.5,
                source="user_input"
            )

        return self.memory.save_episode(
            content=text,
            interpretation=interpretation,
            response=response,
            confidence=reasoning[
                "confidence"
            ],
            uncertainty=reasoning[
                "uncertainty"
            ]
        )

    def cycle(
        self,
        text
    ):

        cycle_id = str(
            uuid.uuid4()
        )

        start_time = (
            self.timestamp()
        )

        self.state.update(
            state="perceiving",
            attention=text
        )

        perception = self.perceive(
            text
        )

        self.state.update(
            state="interpreting"
        )

        interpretation = (
            self.interpret(
                perception
            )
        )

        concepts = (
            self.extract_concepts(
                text
            )
        )

        self.state.update(
            state="recalling"
        )

        memories = self.recall(
            text
        )

        self.state.update(
            state="reasoning"
        )

        reasoning = self.reason(
            interpretation,
            memories,
            concepts
        )

        prediction = self.predict(
            interpretation,
            concepts
        )

        self.state.update(
            state="reflecting",
            uncertainties=[
                reasoning[
                    "uncertainty"
                ]
            ]
        )

        reflection = self.reflect(
            reasoning,
            memories
        )

        self.state.update(
            state="responding"
        )

        response = self.respond(
            interpretation,
            reasoning,
            reflection,
            concepts
        )

        self.state.update(
            state="learning"
        )

        episode = self.learn(
            text,
            interpretation,
            concepts,
            response,
            reasoning
        )

        self.self_model.state[
            "state"
        ] = "idle"

        self.self_model.state[
            "confidence"
        ] = reasoning[
            "confidence"
        ]

        self.self_model.state[
            "uncertainty"
        ] = reasoning[
            "uncertainty"
        ]

        self.self_model.increment_cycles()

        self.state.update(
            state="idle",
            attention=None,
            working_memory=[
                text
            ]
        )

        trace = {

            "cycle_id":
                cycle_id,

            "timestamp":
                start_time,

            "input":
                text,

            "interpretation":
                interpretation,

            "concepts":
                concepts,

            "memories_retrieved":
                len(memories),

            "reasoning":
                reasoning,

            "prediction":
                prediction,

            "reflection":
                reflection,

            "response":
                response,

            "episode_saved":
                episode is not None
        }

        self.memory.save_trace(
            trace
        )

        return trace

    def heartbeat(self):

        stats = (
            self.memory.get_statistics()
        )

        return {

            "status":
                "alive",

            "identity":
                self.self_model.state[
                    "identity"
                ],

            "state":
                self.self_model.state[
                    "state"
                ],

            "cycles":
                self.self_model.state[
                    "total_cycles"
                ],

            "memory":
                stats
        }
