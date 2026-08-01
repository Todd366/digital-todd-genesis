from core.executive.goal_manager import GoalManager
from core.executive.task_queue import TaskQueue
from core.executive.planner import Planner



class ExecutiveEngine:


    def __init__(
        self
    ):

        self.goals = GoalManager()

        self.queue = TaskQueue()

        self.planner = Planner()



    def execute(
        self,
        objective
    ):

        self.goals.create(
            objective
        )


        plan = self.planner.create_plan(
            objective
        )


        for step in plan["steps"]:

            self.queue.add(
                step
            )


        return {

            "objective":
                objective,

            "plan":
                plan,

            "tasks":
                self.queue.tasks

        }
