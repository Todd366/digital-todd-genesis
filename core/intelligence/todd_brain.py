from datetime import datetime, timezone


class ToddBrain:


    def __init__(
        self,
        memory_engine=None
    ):

        self.modules = {}

        self.memory_engine = memory_engine

        self.memory = []



    def register_module(
        self,
        name,
        module
    ):

        self.modules[name] = module



    def observe(
        self,
        signal
    ):

        event = {

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "signal":
                signal

        }


        self.memory.append(
            event
        )


        if self.memory_engine:

            self.memory_engine.store(
                event
            )



    def think(
        self,
        context
    ):

        if self.memory_engine:

            memory = self.memory_engine.load()

        else:

            memory = self.memory


        results = {}


        for name, module in self.modules.items():

            results[name] = module.analyse(
                context
            )


        return {

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "observations":
                memory,

            "intelligence":
                results

        }
