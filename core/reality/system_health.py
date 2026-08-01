class SystemHealth:

    """
    System-wide health snapshot.

    Prediction metrics distinguish between:

        total predictions
        resolved predictions
        pending predictions
        confirmed predictions
        contradicted predictions

    Unresolved predictions are never counted
    as successful or failed outcomes.
    """

    def __init__(
        self,
        graph,
        hypotheses,
        predictions,
        ledger,
        evolution
    ):

        self.graph = graph
        self.hypotheses = hypotheses
        self.predictions = predictions
        self.ledger = ledger
        self.evolution = evolution


    def snapshot(self):

        calibration = (
            self.ledger.calibration()
        )


        return {

            "knowledge_nodes":
                (
                    len(
                        self.graph.data.get(
                            "relationships",
                            []
                        )
                    )
                    +
                    len(
                        self.graph.data.get(
                            "facts",
                            []
                        )
                    )
                ),


            "hypotheses":
                len(
                    self.hypotheses.all()
                ),


            "predictions":
                calibration[
                    "total_predictions"
                ],


            "resolved_predictions":
                calibration[
                    "resolved_predictions"
                ],


            "pending_predictions":
                calibration[
                    "pending_predictions"
                ],


            "confirmed_predictions":
                calibration[
                    "confirmed_predictions"
                ],


            "contradicted_predictions":
                calibration[
                    "contradicted_predictions"
                ],


            "prediction_success_rate":
                calibration[
                    "success_rate"
                ],


            "calibration_gap":
                calibration[
                    "calibration_gap"
                ],


            "evolution_events":
                len(
                    self.evolution.history()
                )

        }
