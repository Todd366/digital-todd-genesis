from core.reflection.error_detector import ErrorDetector
from core.reflection.reflection_engine import ReflectionEngine
from core.reflection.adaptation_engine import AdaptationEngine



class ReflectionManager:


    def __init__(self):

        self.detector = ErrorDetector()

        self.reflector = ReflectionEngine()

        self.adapter = AdaptationEngine()



    def process(
        self,
        prediction,
        outcome
    ):

        error = self.detector.compare(
            prediction,
            outcome
        )


        reflection = self.reflector.reflect(
            error
        )


        adaptation = self.adapter.update(
            reflection
        )


        return {

            "reflection":
                reflection,

            "adaptation":
                adaptation

        }
