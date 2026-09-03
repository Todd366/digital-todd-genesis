class PriorityFilter:


    def __init__(self):

        self.priority_terms = [

            "prediction",
            "decision",
            "market",
            "risk",
            "strategy",
            "validation",
            "error",
            "learning"

        ]


    def score(
        self,
        chunk
    ):

        text = chunk.lower()

        score = 0


        for term in self.priority_terms:

            if term in text:

                score += 1


        return score


    def filter(
        self,
        chunks,
        threshold=1
    ):

        return [

            chunk

            for chunk in chunks

            if self.score(chunk)
            >= threshold

        ]
