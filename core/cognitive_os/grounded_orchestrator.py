"""
Digital Todd Grounded Semantic Orchestrator v0.9

Build 002.3 integrates:

- persistent memory
- entities
- semantic graph
- cognitive workspace
- evidence evaluation
- contradiction detection
- goal memory
- grounded reasoning
- provenance
- metacognition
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

from core.knowledge.entities.entity_registry import (
    EntityRegistry
)

from core.knowledge.graph.knowledge_graph import (
    KnowledgeGraph
)

from core.cognitive_os.workspace.cognitive_workspace import (
    CognitiveWorkspace
)

from core.reasoning.grounded_reasoning import (
    GroundedReasoningEngine
)

from core.goals.goal_memory import (
    GoalMemory
)


class GroundedSemanticOrchestrator:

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

        self.entities = (
            EntityRegistry()
        )

        self.graph = (
            KnowledgeGraph()
        )

        self.reasoning = (
            GroundedReasoningEngine()
        )

        self.goals = (
            GoalMemory()
        )

    def timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def detect_intent(
        self,
        text
    ):

        lower = text.lower()

        if (
            "what do you know"
            in lower
        ):

            return "knowledge_query"

        if (
            "what are your goals"
            in lower
            or
            "what is your goal"
            in lower
        ):

            return "goal_query"

        if (
            "why do you believe"
            in lower
            or
            "why do you know"
            in lower
        ):

            return "provenance_query"

        if (
            "who are you"
            in lower
        ):

            return "self_query"

        if "?" in text:

            return "question"

        if any(

            word
            in lower

            for word
            in [

                "build",

                "create",

                "make",

                "develop",

                "want",

                "plan",

                "goal"

            ]

        ):

            return "goal_or_creation"

        if any(

            phrase
            in lower

            for phrase
            in [

                "my name is",

                "i am",

                "i'm"

            ]

        ):

            return "identity_statement"

        return "statement"

    def extract_concepts(
        self,
        text
    ):

        stopwords = {

            "the",
            "this",
            "that",
            "what",
            "about",
            "know",
            "your",
            "you",
            "are",
            "is",
            "and",
            "the",
            "for",
            "with",
            "from",
            "have",
            "want",
            "will",
            "can",
            "into",
            "does",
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
                word.lower()
                .strip()
            )

            if (

                len(clean) > 3

                and clean
                not in stopwords

                and clean
                not in concepts

            ):

                concepts.append(
                    clean
                )

        return concepts

    def identify_entities(
        self,
        text
    ):

        found = []

        lower = text.lower()

        for entity in (
            self.entities.all()
        ):

            if (
                entity[
                    "name"
                ].lower()
                in lower
            ):

                found.append(
                    entity
                )

        if (
            "my name is"
            in lower
        ):

            match = re.search(

                r"my name is "
                r"([A-Za-z0-9_-]+)",

                text,

                re.IGNORECASE

            )

            if match:

                name = (
                    match.group(
                        1
                    )
                )

                entity = (
                    self.entities
                    .create_or_update(

                        name,

                        entity_type="PERSON",

                        confidence=0.95,

                        source=(
                            "explicit_user_statement"
                        )

                    )
                )

                if entity not in found:

                    found.append(
                        entity
                    )

        if (
            "digital todd"
            in lower
        ):

            entity = (
                self.entities
                .create_or_update(

                    "Digital Todd",

                    entity_type="SYSTEM",

                    description=(

                        "A cognitive system "
                        "under development."

                    ),

                    confidence=0.95,

                    source=(
                        "user_project_context"
                    )

                )
            )

            if entity not in found:

                found.append(
                    entity
                )

        if (
            "digital todd genesis"
            in lower
        ):

            entity = (
                self.entities
                .create_or_update(

                    "Digital Todd Genesis",

                    entity_type="PROJECT",

                    description=(

                        "The project for "
                        "building Digital Todd."

                    ),

                    confidence=0.95,

                    source=(
                        "user_project_context"
                    )

                )
            )

            if entity not in found:

                found.append(
                    entity
                )

        return found

    def retrieve_claims(
        self,
        text
    ):

        claims = []

        graph = self.graph.data

        for relationship in graph.get(
            "relationships",
            []
        ):

            claims.append(

                {

                    "subject":
                        relationship.get(
                            "subject"
                        ),

                    "relation":
                        relationship.get(
                            "relation"
                        ),

                    "object":
                        relationship.get(
                            "object"
                        ),

                    "confidence":
                        relationship.get(
                            "confidence",
                            0.5
                        ),

                    "source":
                        relationship.get(
                            "source",
                            "knowledge_graph"
                        ),

                    "provenance":
                        relationship.get(
                            "timestamp"
                        )
                }

            )

        for fact in graph.get(
            "facts",
            []
        ):

            claims.append(

                {

                    "subject":
                        fact.get(
                            "subject"
                        ),

                    "relation":
                        fact.get(
                            "predicate",
                            fact.get(
                                "relation"
                            )
                        ),

                    "object":
                        fact.get(
                            "value",
                            fact.get(
                                "object"
                            )
                        ),

                    "confidence":
                        fact.get(
                            "confidence",
                            0.5
                        ),

                    "source":
                        fact.get(
                            "source",
                            "knowledge_graph"
                        ),

                    "provenance":
                        fact.get(
                            "timestamp"
                        )
                }

            )

        return claims

    def build_workspace(
        self,
        text
    ):

        workspace = (
            CognitiveWorkspace(

                cycle_id=str(
                    uuid.uuid4()
                ),

                input_text=text,

                attention=text

            )
        )

        workspace.concepts = (
            self.extract_concepts(
                text
            )
        )

        workspace.entities = (
            self.identify_entities(
                text
            )
        )

        memories = (
            self.memory.search_episodes(
                text
            )
        )

        workspace.memories = (
            memories
        )

        for memory in memories:

            workspace.add_evidence(

                source=(
                    "episodic_memory"
                ),

                content=memory[
                    "content"
                ],

                confidence=memory.get(
                    "confidence",
                    0.5
                )

            )

        claims = (
            self.retrieve_claims(
                text
            )
        )

        for claim in claims:

            subject = str(
                claim.get(
                    "subject",
                    ""
                )
            ).lower()

            object_ = str(
                claim.get(
                    "object",
                    ""
                )
            ).lower()

            text_lower = (
                text.lower()
            )

            if (

                subject
                in text_lower

                or object_
                in text_lower

            ):

                workspace.add_evidence(

                    source=(
                        "knowledge_graph"
                    ),

                    content=claim,

                    confidence=claim.get(
                        "confidence",
                        0.5
                    )

                )

        return workspace

    def process_goal(
        self,
        text,
        workspace
    ):

        lower = text.lower()

        if (
            "digital todd"
            in lower
            and (
                "learn"
                in lower
                or "cognitive system"
                in lower
            )
        ):

            goal = (
                self.goals.add_goal(

                    description=(

                        "Build Digital Todd "
                        "as a cognitive system "
                        "capable of learning."

                    ),

                    source=(
                        "explicit_user_goal"
                    ),

                    confidence=0.95

                )
            )

            return goal

        if (
            "building digital todd genesis"
            in lower
        ):

            goal = (
                self.goals.add_goal(

                    description=(

                        "Build Digital Todd Genesis."

                    ),

                    source=(
                        "explicit_user_statement"
                    ),

                    confidence=0.95

                )
            )

            return goal

        return None

    def reason(
        self,
        workspace,
        intent
    ):

        claims = []

        for evidence in (
            workspace.evidence
        ):

            content = evidence[
                "content"
            ]

            if isinstance(
                content,
                dict
            ):

                claims.append(
                    content
                )

        evaluation = (
            self.reasoning
            .evaluate_claims(
                claims
            )
        )

        contradictions = (
            evaluation[
                "contradictions"
            ]
        )

        workspace.contradictions = (
            contradictions
        )

        support_scores = [

            claim.get(
                "support_score",
                0
            )

            for claim
            in evaluation[
                "claims"
            ]

        ]

        if support_scores:

            workspace.confidence = round(

                sum(
                    support_scores
                )
                / len(
                    support_scores
                ),

                3

            )

        elif workspace.memories:

            workspace.confidence = 0.55

        else:

            workspace.confidence = 0.25

        if contradictions:

            workspace.confidence = max(

                0.15,

                workspace.confidence
                - 0.20

            )

            workspace.add_question(

                "Which conflicting claim "
                "should be trusted?"

            )

        workspace.uncertainty = round(

            1.0
            - workspace.confidence,

            3

        )

        if (
            workspace.confidence
            < 0.60
        ):

            workspace.add_question(

                "What evidence would "
                "increase confidence?"

            )

        return evaluation

    def reflect(
        self,
        workspace,
        intent,
        evaluation
    ):

        reflection = {

            "intent":
                intent,

            "known":
                workspace.confidence
                >= 0.60,

            "uncertain":
                workspace.uncertainty
                >= 0.40,

            "confidence":
                workspace.confidence,

            "uncertainty":
                workspace.uncertainty,

            "evidence_count":
                len(
                    workspace.evidence
                ),

            "contradiction_count":
                len(
                    workspace.contradictions
                ),

            "internal_questions":
                workspace.internal_questions,

            "metacognitive_statement": (

                "I know what my current "
                "evidence supports, but I "
                "must distinguish evidence "
                "from inference."
            )
        }

        workspace.reflection = (
            reflection
        )

        return reflection

    def knowledge_response(
        self,
        text,
        workspace
    ):

        claims = []

        for evidence in (
            workspace.evidence
        ):

            content = evidence[
                "content"
            ]

            if isinstance(
                content,
                dict
            ):

                claims.append(
                    content
                )

        if not claims:

            return (

                "I searched my current "
                "knowledge graph and "
                "persistent memory, but "
                "I do not yet have enough "
                "structured evidence to "
                "answer confidently."

            )

        response = (

            "Based on my current "
            "grounded knowledge, I have "
            "the following evidence:\n\n"

        )

        seen = set()

        for claim in claims:

            key = (

                str(
                    claim.get(
                        "subject"
                    )
                ),

                str(
                    claim.get(
                        "relation"
                    )
                ),

                str(
                    claim.get(
                        "object"
                    )
                )

            )

            if key in seen:

                continue

            seen.add(
                key
            )

            classification = (
                self.reasoning
                .classify_claim(
                    claim
                )
            )

            confidence = float(
                claim.get(
                    "confidence",
                    0.5
                )
            )

            response += (

                f"- {claim.get('subject')} "
                f"{claim.get('relation')} "
                f"{claim.get('object')}.\n"

                f"  Type: {classification}\n"

                f"  Source: "
                f"{claim.get('source')}\n"

                f"  Confidence: "
                f"{confidence:.0%}\n\n"

            )

        if workspace.contradictions:

            response += (

                "CONTRADICTIONS DETECTED:\n"

            )

            for contradiction in (
                workspace.contradictions
            ):

                response += (

                    f"- {contradiction}\n"

                )

            response += "\n"

        response += (

            f"Overall reasoning confidence: "
            f"{workspace.confidence:.0%}\n"

            f"Overall uncertainty: "
            f"{workspace.uncertainty:.0%}"

        )

        return response

    def goal_response(
        self
    ):

        goals = (
            self.goals.active_goals()
        )

        if not goals:

            return (

                "I currently have no "
                "persisted active goals."

            )

        response = (

            "My currently persisted "
            "active goals are:\n\n"

        )

        for goal in goals:

            response += (

                f"- {goal['description']}\n"

                f"  Confidence: "
                f"{goal['confidence']:.0%}\n"

                f"  Observations: "
                f"{goal['observations']}\n\n"

            )

        return response

    def provenance_response(
        self,
        workspace
    ):

        if not workspace.evidence:

            return (

                "I do not currently have "
                "sufficient evidence to explain "
                "why I believe a claim."

            )

        response = (

            "Here is why my current reasoning "
            "believes the available information:\n\n"

        )

        for evidence in workspace.evidence:

            response += (

                f"Source: "
                f"{evidence['source']}\n"

                f"Evidence: "
                f"{evidence['content']}\n"

                f"Confidence: "
                f"{evidence['confidence']:.0%}\n\n"

            )

        return response

    def respond(
        self,
        text,
        intent,
        workspace
    ):

        if (
            intent
            == "knowledge_query"
        ):

            return self.knowledge_response(

                text,

                workspace

            )

        if (
            intent
            == "goal_query"
        ):

            return self.goal_response()

        if (
            intent
            == "provenance_query"
        ):

            return self.provenance_response(

                workspace

            )

        if (
            intent
            == "self_query"
        ):

            return (

                "I am Digital Todd, "
                "a cognitive system under "
                "development. I maintain "
                "persistent memory, semantic "
                "knowledge, evidence evaluation, "
                "goals, uncertainty tracking, "
                "and grounded reasoning."

            )

        if (
            intent
            == "goal_or_creation"
        ):

            return (

                "I recognise this as a "
                "goal or creation intention. "
                "I have evaluated the input "
                "and stored relevant long-term "
                "goals where the evidence is "
                "explicit enough."

            )

        if (
            intent
            == "identity_statement"
        ):

            return (

                "I have recognised this as "
                "explicit identity information "
                "and will preserve it as "
                "structured knowledge."

            )

        return (

            "I processed the input through "
            "my grounded cognitive workspace. "

            f"I identified "
            f"{len(workspace.entities)} "
            "entities, "

            f"{len(workspace.evidence)} "
            "evidence items, and "

            f"{len(workspace.contradictions)} "
            "potential contradictions."

        )

    def learn(
        self,
        text,
        intent,
        workspace,
        response
    ):

        goal = self.process_goal(

            text,

            workspace

        )

        lower = text.lower()

        if (
            "my name is todd"
            in lower
        ):

            self.graph.add_fact(

                "Todd",

                "is",

                "the creator of Digital Todd Genesis",

                confidence=0.95,

                source=(
                    "explicit_user_statement"
                )

            )

        if (
            "building digital todd genesis"
            in lower
        ):

            self.graph.add_relationship(

                "Todd",

                "building",

                "Digital Todd Genesis",

                confidence=0.95,

                source=(
                    "explicit_user_statement"
                )

            )

        if (
            "digital todd"
            in lower
            and
            "cognitive system"
            in lower
        ):

            self.graph.add_relationship(

                "Digital Todd",

                "intended_to_be",

                "cognitive system",

                confidence=0.90,

                source="user_goal"

            )

        if (
            "can learn"
            in lower
            or
            "to learn"
            in lower
        ):

            self.graph.add_relationship(

                "Digital Todd",

                "goal",

                "learning",

                confidence=0.90,

                source="user_goal"

            )

        self.memory.save_episode(

            content=text,

            interpretation={

                "intent":
                    intent

            },

            response=response,

            confidence=workspace.confidence,

            uncertainty=workspace.uncertainty

        )

        return goal

    def cycle(
        self,
        text
    ):

        intent = (
            self.detect_intent(
                text
            )
        )

        self.state.update(

            state="grounded_reasoning",

            attention=text

        )

        workspace = (
            self.build_workspace(
                text
            )
        )

        evaluation = (
            self.reason(

                workspace,

                intent

            )
        )

        reflection = (
            self.reflect(

                workspace,

                intent,

                evaluation

            )
        )

        response = (
            self.respond(

                text,

                intent,

                workspace

            )
        )

        goal = (
            self.learn(

                text,

                intent,

                workspace,

                response

            )
        )

        self.self_model.update(

            state="idle",

            confidence=(
                workspace.confidence
            ),

            uncertainty=(
                workspace.uncertainty
            )

        )

        self.self_model.increment_cycles()

        self.state.update(

            state="idle",

            attention=None,

            working_memory=[

                workspace.snapshot()

            ],

            uncertainties=[

                workspace.uncertainty

            ],

            hypotheses=(

                workspace.hypotheses

            )

        )

        trace = {

            "cycle_id":
                workspace.cycle_id,

            "timestamp":
                self.timestamp(),

            "input":
                text,

            "intent":
                intent,

            "workspace":
                workspace.snapshot(),

            "reflection":
                reflection,

            "goal_created":
                goal,

            "response":
                response

        }

        self.memory.save_trace(

            trace

        )

        return trace

    def heartbeat(self):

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

            "entities":
                self.entities.statistics(),

            "knowledge":
                self.graph.statistics(),

            "goals":
                self.goals.statistics(),

            "memory":
                self.memory.get_statistics()

        }
