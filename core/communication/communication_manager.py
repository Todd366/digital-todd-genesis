from core.communication.language_engine import LanguageEngine
from core.communication.explanation_engine import ExplanationEngine
from core.communication.report_engine import ReportEngine



class CommunicationManager:


    def __init__(
        self
    ):

        self.language = LanguageEngine()

        self.explainer = ExplanationEngine()

        self.reporter = ReportEngine()



    def speak(
        self,
        data
    ):

        return self.language.format(
            data
        )



    def explain(
        self,
        decision,
        reasoning
    ):

        return self.explainer.explain(
            decision,
            reasoning
        )



    def report(
        self,
        state
    ):

        return self.reporter.generate(
            state
        )
