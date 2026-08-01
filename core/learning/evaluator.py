class Evaluator:


    def evaluate(
        self,
        action_result
    ):

        success = (
            action_result.get(
                "status"
            )
            ==
            "completed"
        )


        return {

            "success":
                success,

            "score":
                100
                if success
                else 0,

            "feedback":
                "positive"
                if success
                else "requires improvement"

        }
