from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List
from uuid import uuid4


def utc_now():

    return datetime.now(
        timezone.utc
    ).isoformat()


@dataclass
class DialogueTurn:

    role: str

    content: str


class SelfDialogue:

    def __init__(self):

        self.session_id = str(
            uuid4()
        )

        self.started_at = utc_now()

        self.turns: List[
            DialogueTurn
        ] = []


    def proposer(
        self,
        observation: str
    ):

        content = (

            "Candidate interpretation: "

            + observation

            +

            "\n\nThis interpretation "
            "is provisional and requires "
            "evidence."

        )

        turn = DialogueTurn(
            "PROPOSER",
            content
        )

        self.turns.append(turn)

        return turn


    def critic(
        self,
        observation: str
    ):

        content = (

            "Critical examination:\n"

            "- What evidence supports this?\n"

            "- What evidence contradicts this?\n"

            "- What assumptions are present?\n"

            "- What alternative explanations exist?\n"

            "- What information is missing?"

        )

        turn = DialogueTurn(
            "CRITIC",
            content
        )

        self.turns.append(turn)

        return turn


    def evidence_check(
        self,
        evidence_count: int
    ):

        if evidence_count == 0:

            result = (

                "No evidence was automatically "
                "linked. The claim remains "
                "unverified."

            )

        else:

            result = (

                f"{evidence_count} potentially "
                "relevant evidence items found. "
                "Further validation is required."

            )


        turn = DialogueTurn(
            "EVIDENCE",
            result
        )

        self.turns.append(turn)

        return turn


    def synthesize(
        self,
        observation: str,
        evidence_count: int
    ):

        if evidence_count == 0:

            status = "hypothesis"

            confidence = 0.30

        elif evidence_count < 3:

            status = "provisional_belief"

            confidence = 0.55

        else:

            status = "supported_candidate"

            confidence = 0.70


        content = (

            f"Subject: {observation}\n"

            f"Epistemic status: {status}\n"

            f"Initial confidence: {confidence}\n"

            "Decision: preserve the claim "
            "without treating it as established fact."

        )


        turn = DialogueTurn(
            "SYNTHESIZER",
            content
        )

        self.turns.append(turn)

        return turn


    def export(self):

        return {

            "session_id":
                self.session_id,

            "started_at":
                self.started_at,

            "turns":

                [

                    {

                        "role":
                            turn.role,

                        "content":
                            turn.content,

                    }

                    for turn in self.turns

                ],

        }
