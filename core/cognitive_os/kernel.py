"""
Digital Todd Cognitive Kernel
Build 002

The kernel coordinates the cognitive cycle:

PERCEIVE
    -> REMEMBER
    -> INTERPRET
    -> REASON
    -> REFLECT
    -> RESPOND
    -> LEARN
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List
import uuid


@dataclass
class CognitiveEvent:
    event_id: str
    timestamp: str
    event_type: str
    payload: Dict[str, Any]


@dataclass
class SelfModel:
    identity: str = "Digital Todd"
    state: str = "idle"
    active_goal: str | None = None
    confidence: float = 0.0
    uncertainty: float = 1.0
    capabilities: List[str] = field(default_factory=list)


@dataclass
class CognitiveState:
    cycle_id: str
    input_text: str
    interpretation: Dict[str, Any]
    memories: List[Dict[str, Any]]
    reasoning: Dict[str, Any]
    reflection: Dict[str, Any]
    response: str
    confidence: float
    uncertainty: float


class CognitiveKernel:

    def __init__(self):
        self.self_model = SelfModel(
            capabilities=[
                "perception",
                "memory",
                "reasoning",
                "reflection",
                "uncertainty_detection",
                "self_monitoring",
                "learning"
            ]
        )

        self.working_memory: List[Dict[str, Any]] = []
        self.episodic_memory: List[Dict[str, Any]] = []
        self.semantic_memory: Dict[str, Any] = {}
        self.events: List[CognitiveEvent] = []

    def emit(self, event_type: str, payload: Dict[str, Any]):
        event = CognitiveEvent(
            event_id=str(uuid.uuid4()),
            timestamp=datetime.now(timezone.utc).isoformat(),
            event_type=event_type,
            payload=payload
        )

        self.events.append(event)

        return event

    def perceive(self, text: str):

        self.self_model.state = "perceiving"

        self.emit(
            "PERCEPTION",
            {
                "text": text
            }
        )

        return {
            "text": text,
            "length": len(text),
            "tokens": text.split()
        }

    def interpret(self, perception):

        self.self_model.state = "interpreting"

        text = perception["text"].lower()

        if "?" in text:
            intent = "question"
        elif any(
            word in text
            for word in [
                "build",
                "create",
                "make",
                "develop"
            ]
        ):
            intent = "creation"
        elif any(
            word in text
            for word in [
                "why",
                "how",
                "what",
                "explain"
            ]
        ):
            intent = "information"
        else:
            intent = "statement"

        interpretation = {
            "intent": intent,
            "original_text": perception["text"]
        }

        self.emit(
            "INTERPRETATION",
            interpretation
        )

        return interpretation

    def recall(self, interpretation):

        self.self_model.state = "recalling"

        memories = []

        query = interpretation["original_text"].lower()

        for memory in self.episodic_memory:

            content = str(
                memory.get("content", "")
            ).lower()

            if any(
                token in content
                for token in query.split()
                if len(token) > 3
            ):
                memories.append(memory)

        self.emit(
            "MEMORY_RECALL",
            {
                "matches": len(memories)
            }
        )

        return memories

    def reason(
        self,
        interpretation,
        memories
    ):

        self.self_model.state = "reasoning"

        uncertainty = 0.5

        if memories:
            confidence = 0.75
            basis = "relevant episodic memory found"
        else:
            confidence = 0.35
            basis = "limited internal evidence"

        reasoning = {
            "intent": interpretation["intent"],
            "basis": basis,
            "confidence": confidence,
            "uncertainty": uncertainty
        }

        self.emit(
            "REASONING",
            reasoning
        )

        return reasoning

    def reflect(
        self,
        interpretation,
        reasoning
    ):

        self.self_model.state = "reflecting"

        reflection = {
            "known": reasoning["confidence"] >= 0.5,
            "uncertain": reasoning["uncertainty"] >= 0.5,
            "needs_more_information": reasoning["confidence"] < 0.5,
            "question": interpretation["original_text"]
        }

        self.emit(
            "REFLECTION",
            reflection
        )

        return reflection

    def generate_response(
        self,
        interpretation,
        reasoning,
        reflection
    ):

        self.self_model.state = "responding"

        if reflection["needs_more_information"]:

            response = (
                "I understand the input, but my current internal "
                "knowledge is insufficient to reason about it with "
                "high confidence. I have marked the uncertainty "
                "so the system can investigate or learn more."
            )

        else:

            response = (
                f"I understand this as a "
                f"{interpretation['intent']} request. "
                f"My current confidence is "
                f"{reasoning['confidence']:.0%}."
            )

        self.emit(
            "RESPONSE",
            {
                "response": response
            }
        )

        return response

    def learn(
        self,
        input_text,
        interpretation,
        response
    ):

        self.self_model.state = "learning"

        memory = {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "content": input_text,

            "interpretation": interpretation,

            "response": response
        }

        self.episodic_memory.append(memory)

        self.emit(
            "LEARNING",
            {
                "memory_created": True
            }
        )

    def cycle(
        self,
        text: str
    ) -> CognitiveState:

        cycle_id = str(uuid.uuid4())

        self.emit(
            "CYCLE_START",
            {
                "cycle_id": cycle_id
            }
        )

        perception = self.perceive(text)

        interpretation = self.interpret(
            perception
        )

        memories = self.recall(
            interpretation
        )

        reasoning = self.reason(
            interpretation,
            memories
        )

        reflection = self.reflect(
            interpretation,
            reasoning
        )

        response = self.generate_response(
            interpretation,
            reasoning,
            reflection
        )

        self.learn(
            text,
            interpretation,
            response
        )

        self.self_model.confidence = (
            reasoning["confidence"]
        )

        self.self_model.uncertainty = (
            reasoning["uncertainty"]
        )

        self.self_model.state = "idle"

        self.emit(
            "CYCLE_END",
            {
                "cycle_id": cycle_id
            }
        )

        return CognitiveState(
            cycle_id=cycle_id,
            input_text=text,
            interpretation=interpretation,
            memories=memories,
            reasoning=reasoning,
            reflection=reflection,
            response=response,
            confidence=reasoning["confidence"],
            uncertainty=reasoning["uncertainty"]
        )
