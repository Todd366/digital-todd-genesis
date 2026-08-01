from core.autonomy.curiosity_engine import CuriosityEngine
from core.autonomy.goal_generator import GoalGenerator
from core.autonomy.motivation_engine import MotivationEngine



class AutonomyManager:


    def __init__(self):

        self.curiosity = CuriosityEngine()

        self.generator = GoalGenerator()

        self.motivation = MotivationEngine()



    def evaluate(
        self,
        knowledge,
        capabilities
    ):

        gaps = self.curiosity.inspect(
            knowledge,
            capabilities
        )


        goals = self.generator.generate(
            gaps
        )


        return [

            self.motivation.score(
                goal
            )

            for goal in goals

        ]
