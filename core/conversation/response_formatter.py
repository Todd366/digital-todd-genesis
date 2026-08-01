class ResponseFormatter:


    def format(
        self,
        response,
        confidence=None
    ):

        result = {

            "response":
                response,

            "confidence":
                confidence

        }


        return result
