class ReflectionEngine:


    def reflect(
        self,
        error
    ):

        if error["matched"]:

            lesson = "Prediction confirmed."

        else:

            lesson = (
                "Prediction failed. "
                "Model requires adjustment."
            )


        return {

            "error":
                error,

            "lesson":
                lesson

        }
