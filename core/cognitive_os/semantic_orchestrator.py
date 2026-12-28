"""
Digital Todd Semantic Cognitive Orchestrator v0.8

Transforms:

INPUT
    ->
PERCEPTION
    ->
ENTITY RECOGNITION
    ->
MEMORY RETRIEVAL
    ->
KNOWLEDGE GRAPH
    ->
EVIDENCE
    ->
HYPOTHESIS
    ->
REASONING
    ->
REFLECTION
    ->
GROUNDED RESPONSE
    ->
LEARNING

No foundation model required.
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


class SemanticCognitiveOrchestrator:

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

        self.persistence_warnings = {}

    def _safe_state_update(self, **changes):
        try:
            self.state.update(**changes)
            return True
        except (RuntimeError, OSError) as exc:
            if (
                isinstance(exc, RuntimeError)
                and not getattr(self.state, "write_blocked", False)
            ):
                raise
            self.persistence_warnings["cognitive_state"] = (
                list(getattr(self.state, "load_errors", [])) or [str(exc)]
            )
            return False

    def _safe_self_model_update(self, **changes):
        try:
            self.self_model.update(**changes)
            return True
        except (RuntimeError, OSError) as exc:
            if (
                isinstance(exc, RuntimeError)
                and not getattr(self.self_model, "write_blocked", False)
            ):
                raise
            self.persistence_warnings["self_model"] = (
                list(getattr(self.self_model, "load_errors", [])) or [str(exc)]
            )
            return False

    def _safe_self_model_increment(self):
        try:
            self.self_model.increment_cycles()
            return True
        except (RuntimeError, OSError) as exc:
            if (
                isinstance(exc, RuntimeError)
                and not getattr(self.self_model, "write_blocked", False)
            ):
                raise
            self.persistence_warnings["self_model"] = (
                list(getattr(self.self_model, "load_errors", [])) or [str(exc)]
            )
            return False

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
            "why",
            "about"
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

    def detect_intent(
        self,
        text
    ):

        lower = (
            text.lower()
        )

        if (
            "what do you know"
            in lower
        ):

            return "knowledge_query"

        if (
            "who are you"
            in lower
        ):

            return "self_query"

        if (
            "what is your"
            in lower
        ):

            return "self_query"

        if "?" in text:

            return "question"

        if any(
            word in lower
            for word in [
                "build",
                "create",
                "make",
                "develop",
                "want",
                "plan"
            ]
        ):

            return "goal_or_creation"

        if any(
            word in lower
            for word in [
                "my name is",
                "i am",
                "i'm"
            ]
        ):

            return "identity_statement"

        return "statement"

    def _safe_create_entity(
        self,
        name,
        entity_type,
        description="",
        confidence=0.8,
        source="user_input",
    ):
        try:
            return self.entities.create_or_update(
                name,
                entity_type=entity_type,
                description=description,
                confidence=confidence,
                source=source,
            )
        except (RuntimeError, OSError) as exc:
            if (
                isinstance(exc, RuntimeError)
                and not getattr(self.entities, "write_blocked", False)
            ):
                raise
            self.persistence_warnings["entity_registry"] = (
                list(getattr(self.entities, "load_errors", [])) or [str(exc)]
            )
            return {
                "id": None,
                "name": name,
                "normalized_name": self.entities.normalize(name),
                "type": entity_type,
                "confidence": confidence,
                "source": source,
                "observations": 1,
                "first_seen": None,
                "last_seen": None,
                "description": description,
            }

    def identify_entities(
        self,
        text,
        concepts
    ):

        found = []

        # Known entities first.

        for entity in self.entities.all():

            name = entity[
                "name"
            ]

            if (
                name.lower()
                in text.lower()
            ):

                found.append(
                    entity
                )

        # Explicit identity pattern.

        identity_match = re.search(
            r"my name is ([A-Za-z0-9_-]+)",
            text,
            re.IGNORECASE
        )

        if identity_match:

            name = (
                identity_match
                .group(1)
            )

            entity = self._safe_create_entity(
                name,
                entity_type="PERSON",
                confidence=0.95,
                source="explicit_user_statement",
            )

            if entity not in found:

                found.append(
                    entity
                )

        # Recognise Digital Todd.

        if (
            "digital todd"
            in text.lower()
        ):

            entity = self._safe_create_entity(
                "Digital Todd",
                entity_type="SYSTEM",
                description="A cognitive system under development.",
                confidence=0.95,
                source="user_project_context",
            )

            if entity not in found:

                found.append(
                    entity
                )

        # Recognise Genesis.

        if (
            "digital todd genesis"
            in text.lower()
        ):

            entity = self._safe_create_entity(
                "Digital Todd Genesis",
                entity_type="PROJECT",
                description="The project for building Digital Todd.",
                confidence=0.95,
                source="user_project_context",
            )

            if entity not in found:

                found.append(
                    entity
                )

        return found

    def infer_relationships(
        self,
        text,
        entities
    ):

        lower = (
            text.lower()
        )

        names = {
            entity[
                "normalized_name"
            ]:
                entity[
                    "name"
                ]

            for entity in entities
        }

        relationships = []

        if (
            "my name is"
            in lower
        ):

            person = names.get(
                "todd"
            )

            if person:

                relationships.append(
                    (
                        person,
                        "identity",
                        "Todd"
                    )
                )

        if (
            "building digital todd"
            in lower
        ):

            person = names.get(
                "todd"
            )

            genesis = names.get(
                "digital todd genesis"
            )

            if person and genesis:

                relationships.append(
                    (
                        person,
                        "building",
                        genesis
                    )
                )

        if (
            "digital todd"
            in lower
            and (
                "cognitive system"
                in lower
                or "cognitive"
                in lower
            )
        ):

            digital_todd = names.get(
                "digital todd"
            )

            if digital_todd:

                relationships.append(
                    (
                        digital_todd,
                        "intended_capability",
                        "cognitive system"
                    )
                )

        if (
            "can learn"
            in lower
            or "to learn"
            in lower
            or "learning"
            in lower
        ):

            digital_todd = names.get(
                "digital todd"
            )

            if digital_todd:

                relationships.append(
                    (
                        digital_todd,
                        "goal",
                        "learning"
                    )
                )

        return relationships

    def retrieve_relevant_knowledge(
        self,
        text,
        entities,
        concepts
    ):

        memories = (
            self.memory.search_episodes(
                text
            )
        )

        graph_results = []

        for entity in entities:

            graph_results.extend(
                self.graph.find_about(
                    entity[
                        "name"
                    ]
                )
            )

        # Search known concepts.

        for concept in concepts:

            entity = (
                self.entities.get(
                    concept
                )
            )

            if entity:

                graph_results.extend(
                    self.graph.find_about(
                        entity[
                            "name"
                        ]
                    )
                )

        return (
            memories,
            graph_results
        )

    def build_workspace(
        self,
        text
    ):

        cycle_id = str(
            uuid.uuid4()
        )

        workspace = (
            CognitiveWorkspace(
                cycle_id=cycle_id,
                input_text=text,
                attention=text
            )
        )

        concepts = (
            self.extract_concepts(
                text
            )
        )

        workspace.concepts = concepts

        entities = (
            self.identify_entities(
                text,
                concepts
            )
        )

        workspace.entities = entities

        memories, graph_results = (
            self.retrieve_relevant_knowledge(
                text,
                entities,
                concepts
            )
        )

        workspace.memories = memories

        for memory in memories:

            workspace.add_evidence(
                source="episodic_memory",
                content=memory[
                    "content"
                ],
                confidence=memory.get(
                    "confidence",
                    0.5
                )
            )

        for item in graph_results:

            workspace.add_evidence(
                source="knowledge_graph",
                content=item,
                confidence=item.get(
                    "confidence",
                    0.5
                )
            )

        return workspace

    def reason(
        self,
        workspace
    ):

        evidence_count = len(
            workspace.evidence
        )

        strong_evidence = len([

            evidence

            for evidence
            in workspace.evidence

            if evidence[
                "confidence"
            ] >= 0.7

        ])

        if evidence_count:

            confidence = min(
                0.95,
                0.35
                + (
                    strong_evidence
                    * 0.12
                )
                + (
                    min(
                        evidence_count,
                        5
                    )
                    * 0.05
                )
            )

        else:

            confidence = 0.25

        workspace.confidence = round(
            confidence,
            3
        )

        workspace.uncertainty = round(
            1.0 - confidence,
            3
        )

        if not evidence_count:

            workspace.add_question(
                "What additional information "
                "is required to answer this?"
            )

        if (
            workspace.confidence
            < 0.6
        ):

            workspace.add_question(
                "Which parts of my interpretation "
                "are uncertain?"
            )

        for entity in workspace.entities:

            workspace.add_hypothesis(
                (
                    f"{entity['name']} is relevant "
                    "to the current query."
                )
            )

        return workspace

    def reflect(
        self,
        workspace,
        intent
    ):

        reflection = {

            "self_observation":
                (
                    "I am processing a "
                    f"{intent}."
                ),

            "evidence_available":
                len(
                    workspace.evidence
                ),

            "confidence":
                workspace.confidence,

            "uncertainty":
                workspace.uncertainty,

            "known":
                workspace.confidence >= 0.6,

            "needs_more_information":
                workspace.confidence < 0.6,

            "internal_questions":
                workspace.internal_questions,

            "hypotheses":
                workspace.hypotheses
        }

        workspace.reflection = reflection

        return reflection

    def synthesize_knowledge(
        self,
        workspace
    ):

        statements = []

        # Knowledge graph first.

        for evidence in workspace.evidence:

            if (
                evidence[
                    "source"
                ]
                == "knowledge_graph"
            ):

                item = evidence[
                    "content"
                ]

                if (
                    "subject"
                    in item
                    and "relation"
                    in item
                    and "object"
                    in item
                ):

                    statements.append(

                        f"{item['subject']} "
                        f"{item['relation']} "
                        f"{item['object']}."
                    )

                elif (
                    "subject"
                    in item
                    and "predicate"
                    in item
                    and "value"
                    in item
                ):

                    statements.append(

                        f"{item['subject']} "
                        f"{item['predicate']} "
                        f"{item['value']}."
                    )

        # Deduplicate.

        unique = []

        for statement in statements:

            if statement not in unique:

                unique.append(
                    statement
                )

        return unique

    def respond(
        self,
        text,
        intent,
        workspace
    ):

        knowledge = (
            self.synthesize_knowledge(
                workspace
            )
        )

        if (
            intent
            in [
                "knowledge_query",
                "self_query",
                "question"
            ]
        ):

            if knowledge:

                response = (
                    "Based on my current "
                    "internal knowledge, I know "
                    "the following:\n\n"
                )

                response += "\n".join(

                    f"- {item}"

                    for item
                    in knowledge
                )

                response += (

                    "\n\nMy confidence in this "
                    f"knowledge is "
                    f"{workspace.confidence:.0%}. "
                )

                if (
                    workspace.uncertainty
                    >= 0.4
                ):

                    response += (

                        "Some of my understanding "
                        "remains uncertain because "
                        "my knowledge is based on "
                        "limited internal evidence."
                    )

                return response

            return (

                "I searched my current semantic "
                "knowledge graph, persistent memory, "
                "and cognitive workspace, but I do "
                "not yet have enough structured "
                "knowledge to answer confidently. "
                f"My current confidence is "
                f"{workspace.confidence:.0%}."
            )

        if (
            intent
            == "identity_statement"
        ):

            return (

                "I have recognised this as "
                "information about identity. "
                "I have incorporated it into my "
                "persistent knowledge structure."
            )

        if (
            intent
            == "goal_or_creation"
        ):

            return (

                "I recognise this as a goal or "
                "creation intention. I have converted "
                "the relevant information into "
                "structured entities and relationships "
                "so I can reason about it in future "
                "cycles."
            )

        return (

            "I have processed your input and "
            "updated my semantic cognitive workspace. "
            f"I identified {len(workspace.entities)} "
            "entities and "
            f"{len(workspace.concepts)} concepts."
        )

    def learn(
        self,
        text,
        intent,
        workspace,
        response
    ):
        try:
            relationships = self.infer_relationships(
                text,
                workspace.entities
            )

            for subject, relation, object_ in relationships:
                self.graph.add_relationship(
                    subject,
                    relation,
                    object_,
                    confidence=0.85,
                    source="user_input"
                )

            if "my name is todd" in text.lower():
                self.graph.add_fact(
                    "Todd",
                    "is",
                    "the creator of Digital Todd Genesis",
                    confidence=0.95,
                    source="explicit_user_statement"
                )

            if "building digital todd genesis" in text.lower():
                self.graph.add_relationship(
                    "Todd",
                    "building",
                    "Digital Todd Genesis",
                    confidence=0.95,
                    source="explicit_user_statement"
                )

            if (
                "digital todd" in text.lower()
                and "cognitive system" in text.lower()
            ):
                self.graph.add_relationship(
                    "Digital Todd",
                    "intended_to_be",
                    "cognitive system",
                    confidence=0.9,
                    source="user_goal"
                )

            if "can learn" in text.lower() or "to learn" in text.lower():
                self.graph.add_relationship(
                    "Digital Todd",
                    "goal",
                    "learning",
                    confidence=0.9,
                    source="user_goal"
                )

        except (RuntimeError, OSError) as exc:
            if (
                isinstance(exc, RuntimeError)
                and not getattr(self.graph, "write_blocked", False)
            ):
                raise
            self.persistence_warnings["knowledge_graph"] = (
                list(getattr(self.graph, "load_errors", [])) or [str(exc)]
            )

        try:
            self.memory.save_episode(
                content=text,
                interpretation={"intent": intent},
                response=response,
                confidence=workspace.confidence,
                uncertainty=workspace.uncertainty
            )
        except OSError as exc:
            self.persistence_warnings["episodic_memory"] = [str(exc)]

    def cycle(
        self,
        text,
        persist_trace=True
    ):

        self.persistence_warnings = {}

        intent = (
            self.detect_intent(
                text
            )
        )

        self._safe_state_update(
            state="cognitive_workspace",
            attention=text
        )

        workspace = (
            self.build_workspace(
                text
            )
        )

        workspace = (
            self.reason(
                workspace
            )
        )

        reflection = (
            self.reflect(
                workspace,
                intent
            )
        )

        response = (
            self.respond(
                text,
                intent,
                workspace
            )
        )

        self.learn(
            text,
            intent,
            workspace,
            response
        )

        self._safe_self_model_update(
            state="idle",
            confidence=workspace.confidence,
            uncertainty=workspace.uncertainty
        )

        self._safe_self_model_increment()

        self._safe_state_update(
            state="idle",
            attention=None,
            working_memory=[workspace.snapshot()],
            uncertainties=[workspace.uncertainty],
            hypotheses=workspace.hypotheses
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

            "response":
                response,

            "persistence_warnings":
                dict(self.persistence_warnings)
        }

        if persist_trace:
            try:
                self.memory.save_trace(trace)
            except OSError as exc:
                self.persistence_warnings["cognitive_trace"] = [str(exc)]
                trace["persistence_warnings"] = dict(
                    self.persistence_warnings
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

            "memory":
                self.memory.get_statistics()
        }
