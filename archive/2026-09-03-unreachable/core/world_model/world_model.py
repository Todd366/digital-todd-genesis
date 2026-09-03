from core.world_model.observation_engine import ObservationEngine
from core.world_model.entity_memory import EntityMemory
from core.world_model.prediction_engine import PredictionEngine
from core.world_model.outcome_tracker import OutcomeTracker



class WorldModel:


    def __init__(self):

        self.observer = ObservationEngine()

        self.entities = EntityMemory()

        self.predictor = PredictionEngine()

        self.outcomes = OutcomeTracker()



    def process(
        self,
        data
    ):

        observation = self.observer.observe(
            data
        )


        prediction = self.predictor.predict(
            observation
        )


        return {

            "observation":
                observation,

            "prediction":
                prediction,

            "entities":
                self.entities.get()

        }
