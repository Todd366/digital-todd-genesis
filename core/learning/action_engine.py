class ActionEngine:


    def __init__(self):

        self.history = []



    def execute(
        self,
        task,
        context=None
    ):

        result = {

            "task":
                task,

            "context":
                context,

            "status":
                "completed"

        }


        self.history.append(
            result
        )


        return result
