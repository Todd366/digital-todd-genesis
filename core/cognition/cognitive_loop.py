from datetime import datetime, timezone


class CognitiveLoop:


    def __init__(
        self,
        memory,
        knowledge,
        brain,
        system
    ):

        self.memory = memory

        self.knowledge = knowledge

        self.brain = brain

        self.system = system



    def process(
        self,
        input_data
    ):

        observation = {

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "input":
                input_data

        }


        self.memory.store(
            observation
        )


        self.knowledge.assimilate(
            input_data
        )


        thought = self.brain.think(
            input_data
        )


        event = self.system.events.publish(
            "cognition_complete",
            {
                "input":
                    input_data
            }
        )


        return {

            "observation":
                observation,

            "thought":
                thought,

            "event":
                event

        }
