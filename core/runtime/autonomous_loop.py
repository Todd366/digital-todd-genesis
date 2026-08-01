from core.runtime.heartbeat import Heartbeat
from core.runtime.cycle_manager import CycleManager



class AutonomousLoop:


    def __init__(
        self,
        todd
    ):

        self.heartbeat = Heartbeat()

        self.cycles = CycleManager(
            todd
        )



    def run(
        self,
        objective,
        iterations=1
    ):

        results = []


        for _ in range(iterations):

            pulse = self.heartbeat.pulse()


            cycle = self.cycles.run_cycle(
                objective
            )


            results.append(

                {
                    "heartbeat":
                        pulse,

                    "cycle":
                        cycle

                }

            )


        return results
