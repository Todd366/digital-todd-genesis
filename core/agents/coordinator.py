from core.agents.analyst_agent import AnalystAgent
from core.agents.researcher_agent import ResearcherAgent
from core.agents.planner_agent import PlannerAgent
from core.agents.critic_agent import CriticAgent



class Coordinator:


    def __init__(self):

        self.analyst = AnalystAgent()

        self.researcher = ResearcherAgent()

        self.planner = PlannerAgent()

        self.critic = CriticAgent()



    def deliberate(
        self,
        objective
    ):

        analysis = self.analyst.analyse(
            objective
        )

        research = self.researcher.research(
            objective
        )

        plan = self.planner.plan(
            objective
        )

        critique = self.critic.review(
            plan
        )


        return {

            "analysis":
                analysis,

            "research":
                research,

            "plan":
                plan,

            "critique":
                critique

        }
